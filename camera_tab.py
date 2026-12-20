import os
import subprocess
from datetime import datetime
import cv2
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QSlider
)

class InspectionCamTab(QWidget):
    identify_requested = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.save_dir = "/home/ivan/Pictures"
        os.makedirs(self.save_dir, exist_ok=True)
        self.cameras = [("Rear 8M", 0), ("Front 5M", 2), ("USB Borescope", 6)]
        self.cam_idx = 0
        self.rotation = 0
        self.zoom = 1.0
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

        self.status = QLabel("Save Path: /home/ivan/Pictures")
        self.status.setStyleSheet("color:#38bdf8; font-weight:bold;")
        layout.addWidget(self.status)

        zrow = QHBoxLayout()
        self.lbl_zoom = QLabel("Zoom: 1.0x")
        self.lbl_zoom.setStyleSheet("font-size:15px; font-weight:bold; min-width:95px;")
        self.slider_zoom = QSlider(Qt.Horizontal)
        self.slider_zoom.setRange(10, 40)
        self.slider_zoom.setValue(10)
        self.slider_zoom.setStyleSheet("min-height:36px;")
        self.slider_zoom.valueChanged.connect(self._on_zoom)
        self.btn_cross = QPushButton("Crosshair: OFF")
        self.btn_cross.setStyleSheet("min-height:42px; font-size:14px; font-weight:bold;")
        self.btn_cross.clicked.connect(self._toggle_cross)
        zrow.addWidget(self.lbl_zoom); zrow.addWidget(self.slider_zoom, stretch=1); zrow.addWidget(self.btn_cross)
        layout.addLayout(zrow)

        btn_style = "min-height:48px; font-size:15px; font-weight:bold;"
        row1 = QHBoxLayout()
        self.btn_toggle = QPushButton("Start Camera"); self.btn_toggle.setStyleSheet(btn_style); self.btn_toggle.clicked.connect(self.toggle_stream)
        self.btn_switch = QPushButton("Cam: Rear 8M"); self.btn_switch.setStyleSheet(btn_style); self.btn_switch.clicked.connect(self.cycle_camera)
        self.btn_rotate = QPushButton("Rotate: 0°"); self.btn_rotate.setStyleSheet(btn_style); self.btn_rotate.clicked.connect(self.cycle_rotation)
        row1.addWidget(self.btn_toggle); row1.addWidget(self.btn_switch); row1.addWidget(self.btn_rotate)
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

    def _toggle_cross(self):
        self.crosshair = not self.crosshair
        self.btn_cross.setText(f"Crosshair: {'ON' if self.crosshair else 'OFF'}")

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
                self.status.setText(f"Could not open {name} (/dev/video{dev})")
                return
            self.timer.start(40)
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
        if not ok:
            return
        if self.rotation == 90:
            frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        elif self.rotation == 180:
            frame = cv2.rotate(frame, cv2.ROTATE_180)
        elif self.rotation == 270:
            frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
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
        img = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
        self.view.setPixmap(QPixmap.fromImage(img).scaled(self.view.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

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
