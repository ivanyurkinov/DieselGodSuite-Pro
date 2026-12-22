import os
import glob
import subprocess
from datetime import datetime
import cv2
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QSlider
)


def detect_v4l2_cameras():
    found = []
    seen_groups = set()
    for sys_path in sorted(glob.glob("/sys/class/video4linux/video*"),
                           key=lambda p: int(os.path.basename(p).replace("video", ""))):
        dev_name = os.path.basename(sys_path)
        idx = int(dev_name.replace("video", ""))
        name_file = os.path.join(sys_path, "name")
        raw_name = open(name_file, encoding="utf-8", errors="ignore").read().strip() if os.path.exists(name_file) else ""
        caps = subprocess.run(["v4l2-ctl", "-d", f"/dev/{dev_name}", "--info"], capture_output=True, text=True).stdout
        if "Video Capture" not in caps:
            continue
        if "Integrated_Webcam_5M" in raw_name and "5M" in seen_groups:
            continue
        if "Integrated_Webcam_8M" in raw_name and "8M" in seen_groups:
            continue
        if "Integrated_Webcam_8M" in raw_name:
            label = "Rear 8M"
            seen_groups.add("8M")
        elif "Integrated_Webcam_5M" in raw_name:
            label = "Front 5M"
            seen_groups.add("5M")
        else:
            clean = raw_name.split(":")[0].strip() or f"USB Cam {idx}"
            label = f"USB: {clean[:18]}"
        found.append((label, idx))
    return found if found else [("Rear 8M", 0), ("Front 5M", 2)]


class InspectionCamTab(QWidget):
    identify_requested = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.save_dir = "/home/ivan/Pictures"
        os.makedirs(self.save_dir, exist_ok=True)
        self.cameras = detect_v4l2_cameras()
        self.cam_idx = 0
        self.rotation = 0
        self.zoom = 1.0
        self.brightness_offset = 0
        self.crosshair = False
        self.cap = None
        self.torch_on = False
        self.last_frame = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self._build_ui()

    def hideEvent(self, event):
        if self.timer.isActive():
            self.toggle_stream()
            self.status.setText("Camera auto-paused (switched tab) to save battery.")
        super().hideEvent(event)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        self.view = QLabel("Camera Standby — Tap Start Camera")
        self.view.setAlignment(Qt.AlignCenter)
        self.view.setMinimumHeight(300)
        self.view.setStyleSheet("background:#0f172a; color:#94a3b8; font-size:18px; border:1px solid #334155;")
        layout.addWidget(self.view, stretch=1)

        self.status = QLabel(f"Detected {len(self.cameras)} cam(s) | Save Path: /home/ivan/Pictures")
        self.status.setStyleSheet("color:#38bdf8; font-weight:bold;")
        layout.addWidget(self.status)

        zrow = QHBoxLayout()
        self.lbl_zoom = QLabel("Zoom: 1.0x")
        self.lbl_zoom.setStyleSheet("font-size:14px; font-weight:bold; min-width:85px;")
        self.slider_zoom = QSlider(Qt.Horizontal)
        self.slider_zoom.setRange(10, 40)
        self.slider_zoom.setValue(10)
        self.slider_zoom.setStyleSheet("min-height:36px;")
        self.slider_zoom.valueChanged.connect(self._on_zoom)

        self.lbl_bright = QLabel("Gain: 0")
        self.lbl_bright.setStyleSheet("font-size:14px; font-weight:bold; min-width:65px;")
        self.slider_bright = QSlider(Qt.Horizontal)
        self.slider_bright.setRange(-60, 60)
        self.slider_bright.setValue(0)
        self.slider_bright.setStyleSheet("min-height:36px;")
        self.slider_bright.valueChanged.connect(self._on_bright)

        self.btn_cross = QPushButton("Crosshair: OFF")
        self.btn_cross.setStyleSheet("min-height:42px; font-size:14px; font-weight:bold;")
        self.btn_cross.clicked.connect(self._toggle_cross)

        zrow.addWidget(self.lbl_zoom)
        zrow.addWidget(self.slider_zoom, stretch=1)
        zrow.addWidget(self.lbl_bright)
        zrow.addWidget(self.slider_bright, stretch=1)
        zrow.addWidget(self.btn_cross)
        layout.addLayout(zrow)

        btn_style = "min-height:48px; font-size:15px; font-weight:bold;"
        row1 = QHBoxLayout()
        self.btn_toggle = QPushButton("Start Camera")
        self.btn_toggle.setStyleSheet(btn_style)
        self.btn_toggle.clicked.connect(self.toggle_stream)

        first_cam = self.cameras[0][0] if self.cameras else "None"
        self.btn_switch = QPushButton(f"Cam: {first_cam}")
        self.btn_switch.setStyleSheet(btn_style)
        self.btn_switch.clicked.connect(self.cycle_camera)

        self.btn_rescan = QPushButton("🔄 Scan Cams")
        self.btn_rescan.setStyleSheet(btn_style)
        self.btn_rescan.clicked.connect(self.rescan_cameras)

        self.btn_rotate = QPushButton("Rotate: 0°")
        self.btn_rotate.setStyleSheet(btn_style)
        self.btn_rotate.clicked.connect(self.cycle_rotation)

        row1.addWidget(self.btn_toggle)
        row1.addWidget(self.btn_switch)
        row1.addWidget(self.btn_rescan)
        row1.addWidget(self.btn_rotate)
        layout.addLayout(row1)

        row2 = QHBoxLayout()
        self.btn_snap = QPushButton("SNAP PHOTO")
        self.btn_snap.setStyleSheet(btn_style + "background:#16a34a; color:white;")
        self.btn_snap.clicked.connect(self.take_snapshot)

        self.btn_id = QPushButton("🔍 Identify Part & Pinout")
        self.btn_id.setStyleSheet(btn_style + "background:#0284c7; color:white;")
        self.btn_id.clicked.connect(self.identify_part)

        self.btn_flash = QPushButton("Flash / Torch: OFF")
        self.btn_flash.setStyleSheet(btn_style)
        self.btn_flash.clicked.connect(self.toggle_flash)

        row2.addWidget(self.btn_snap, stretch=1)
        row2.addWidget(self.btn_id, stretch=2)
        row2.addWidget(self.btn_flash, stretch=1)
        layout.addLayout(row2)

    def _on_zoom(self, val):
        self.zoom = val / 10.0
        self.lbl_zoom.setText(f"Zoom: {self.zoom:.1f}x")

    def _on_bright(self, val):
        self.brightness_offset = val
        self.lbl_bright.setText(f"Gain: {val:+d}" if val != 0 else "Gain: 0")

    def _toggle_cross(self):
        self.crosshair = not self.crosshair
        self.btn_cross.setText(f"Crosshair: {'ON' if self.crosshair else 'OFF'}")

    def rescan_cameras(self):
        was_running = self.timer.isActive()
        if was_running:
            self.toggle_stream()
        self.cameras = detect_v4l2_cameras()
        usb_indices = [i for i, (lbl, _) in enumerate(self.cameras) if lbl.startswith("USB:")]
        self.cam_idx = usb_indices[0] if usb_indices else 0
        self.btn_switch.setText(f"Cam: {self.cameras[self.cam_idx][0]}")
        cam_list = ", ".join([f"{lbl} (/dev/video{d})" for lbl, d in self.cameras])
        self.status.setText(f"Found: {cam_list}")
        if was_running or usb_indices:
            self.toggle_stream()

    def toggle_stream(self):
        if self.timer.isActive():
            self.timer.stop()
            if self.cap:
                self.cap.release()
                self.cap = None
            self.btn_toggle.setText("Start Camera")
            self.view.setText("Camera Paused")
        else:
            name, dev = self.cameras[self.cam_idx]
            self.cap = cv2.VideoCapture(dev, cv2.CAP_V4L2)
            if not self.cap.isOpened():
                self.status.setText(f"Could not open {name} (/dev/video{dev}) — tap Scan Cams")
                return
            self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            self.timer.start(35)
            self.btn_toggle.setText("Stop Camera")
            self.status.setText(f"Streaming: {name} (/dev/video{dev})")

    def cycle_camera(self):
        was_running = self.timer.isActive()
        if was_running:
            self.toggle_stream()
        self.cam_idx = (self.cam_idx + 1) % len(self.cameras)
        self.btn_switch.setText(f"Cam: {self.cameras[self.cam_idx][0]}")
        if was_running:
            self.toggle_stream()

    def cycle_rotation(self):
        self.rotation = (self.rotation + 90) % 360
        self.btn_rotate.setText(f"Rotate: {self.rotation}°")

    def toggle_flash(self):
        self.torch_on = not self.torch_on
        _, dev = self.cameras[self.cam_idx]
        self.btn_flash.setText(f"Flash / Torch: {'ON' if self.torch_on else 'OFF'}")
        val = "1" if self.torch_on else "0"
        for ctrl in ("led1_mode", "illuminators_1", "backlight_compensation"):
            subprocess.run(["v4l2-ctl", "-d", f"/dev/video{dev}", "-c", f"{ctrl}={val}"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.setStyleSheet("background:#ffffff;" if self.torch_on else "")

    def update_frame(self):
        if not self.cap:
            return
        ok, frame = self.cap.read()
        if not ok or frame is None:
            return
        if self.rotation == 90:
            frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        elif self.rotation == 180:
            frame = cv2.rotate(frame, cv2.ROTATE_180)
        elif self.rotation == 270:
            frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
        if self.brightness_offset != 0:
            frame = cv2.convertScaleAbs(frame, alpha=1.0, beta=self.brightness_offset)
        if self.zoom > 1.0:
            h, w = frame.shape[:2]
            nh, nw = int(h / self.zoom), int(w / self.zoom)
            y1, x1 = (h - nh) // 2, (w - nw) // 2
            frame = cv2.resize(frame[y1:y1+nh, x1:x1+nw], (w, h), interpolation=cv2.INTER_LINEAR)
        self.last_frame = frame.copy()
        if self.crosshair:
            h, w = frame.shape[:2]
            cx, cy = w // 2, h // 2
            cv2.line(frame, (cx - 40, cy), (cx + 40, cy), (0, 255, 0), 2)
            cv2.line(frame, (cx, cy - 40), (cx, cy + 40), (0, 255, 0), 2)
            cv2.circle(frame, (cx, cy), 22, (0, 255, 0), 2)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        img = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888).copy()
        self.view.setPixmap(QPixmap.fromImage(img).scaled(
            self.view.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
        ))

    def take_snapshot(self):
        if self.last_frame is not None:
            path = os.path.join(self.save_dir, datetime.now().strftime("DGS_%Y%m%d_%H%M%S.jpg"))
            cv2.imwrite(path, self.last_frame)
            self.status.setText(f"Saved: {path}")
            return path
        self.status.setText("Start camera before taking a snapshot.")
        return None

    def identify_part(self):
        path = self.take_snapshot()
        if path:
            self.identify_requested.emit(path)
