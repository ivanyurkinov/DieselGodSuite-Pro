import os, struct, zlib
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QLineEdit, QComboBox, QTableWidget, QTableWidgetItem, QFileDialog, QHeaderView, QMessageBox)

class CalWorkbenchTab(QWidget):
    def __init__(self):
        super().__init__()
        self.orig = bytearray()
        self.buf = bytearray()
        self.path = ""
        self._loading = False
        l = QVBoxLayout(self)

        top = QHBoxLayout()
        bload = QPushButton("📂 Load .BIN"); bload.clicked.connect(self._load)
        bsave = QPushButton("💾 Save .BIN"); bsave.clicked.connect(self._save)
        breset = QPushButton("↩ Revert Edits"); breset.setObjectName("s"); breset.clicked.connect(self._revert)
        self.flbl = QLabel("No binary loaded")
        [top.addWidget(x) for x in (bload, bsave, breset, self.flbl)]; l.addLayout(top)

        cfg = QHBoxLayout()
        self.off = QLineEdit("0x0000"); self.off.setMaximumWidth(95)
        self.rows = QLineEdit("16"); self.rows.setMaximumWidth(55)
        self.cols = QLineEdit("16"); self.cols.setMaximumWidth(55)
        self.dtype = QComboBox(); self.dtype.addItems(["Uint8 (Hex)", "Uint16 LE", "Uint16 BE"])
        self.scale = QLineEdit("1.0"); self.scale.setMaximumWidth(65)
        bview = QPushButton("Render Table"); bview.clicked.connect(self._render)
        [cfg.addWidget(x) for x in (QLabel("Offset:"), self.off, QLabel("Rows:"), self.rows, QLabel("Cols:"), self.cols, self.dtype, QLabel("Scale:"), self.scale, bview)]
        l.addLayout(cfg)

        self.tbl = QTableWidget(0, 0)
        self.tbl.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl.itemChanged.connect(self._on_edit)
        l.addWidget(self.tbl)

        bot = QHBoxLayout()
        self.csum = QLabel("Checksums: --")
        self.diff_lbl = QLabel("Modified Cells: 0")
        [bot.addWidget(x) for x in (self.csum, self.diff_lbl)]; l.addLayout(bot)
    def _load(self):
        p, _ = QFileDialog.getOpenFileName(self, "Open ECU Calibration Binary", "", "Binary (*.bin *.ori *.hex);;All (*)")
        if not p: return
        with open(p, "rb") as f: data = f.read()
        self.path = p; self.orig = bytearray(data); self.buf = bytearray(data)
        self.flbl.setText(f"{os.path.basename(p)} ({len(data)} bytes)")
        self._render(); self._update_stats()

    def _revert(self):
        if not self.orig: return
        self.buf = bytearray(self.orig); self._render(); self._update_stats()

    def _save(self):
        if not self.buf: return
        p, _ = QFileDialog.getSaveFileName(self, "Save Modified Binary", self.path + ".mod.bin", "Binary (*.bin)")
        if not p: return
        with open(p, "wb") as f: f.write(self.buf)
        QMessageBox.information(self, "Saved", f"Saved {len(self.buf)} bytes to {os.path.basename(p)}")

    def _render(self):
        if not self.buf: return
        self._loading = True
        try:
            base = int(self.off.text().strip(), 0)
            r_cnt, c_cnt = max(1, int(self.rows.text())), max(1, int(self.cols.text()))
            sc = float(self.scale.text()); dt = self.dtype.currentIndex()
            step = 1 if dt == 0 else 2
            self.tbl.setRowCount(r_cnt); self.tbl.setColumnCount(c_cnt)
            self.tbl.setHorizontalHeaderLabels([f"+{c*step:02X}" for c in range(c_cnt)])
            self.tbl.setVerticalHeaderLabels([f"0x{base + r*c_cnt*step:04X}" for r in range(r_cnt)])
            for r in range(r_cnt):
                for c in range(c_cnt):
                    addr = base + (r * c_cnt + c) * step
                    if addr + step > len(self.buf): continue
                    if dt == 0:
                        val = self.buf[addr]; txt = f"{val:02X}" if sc == 1.0 else f"{val*sc:.2f}"
                        changed = self.buf[addr] != self.orig[addr]
                    else:
                        fmt = "<H" if dt == 1 else ">H"
                        val = struct.unpack_from(fmt, self.buf, addr)[0]
                        oval = struct.unpack_from(fmt, self.orig, addr)[0]
                        txt = f"{val*sc:.2f}" if sc != 1.0 else str(val)
                        changed = val != oval
                    it = QTableWidgetItem(txt)
                    if changed: it.setBackground(QColor("#7D4E00"))
                    self.tbl.setItem(r, c, it)
        except Exception as e:
            QMessageBox.warning(self, "Parse Error", str(e))
        self._loading = False
    def _on_edit(self, item):
        if self._loading or not self.buf: return
        try:
            base = int(self.off.text().strip(), 0)
            c_cnt = self.tbl.columnCount(); sc = float(self.scale.text()); dt = self.dtype.currentIndex()
            step = 1 if dt == 0 else 2
            addr = base + (item.row() * c_cnt + item.column()) * step
            raw_txt = item.text().strip()
            if dt == 0:
                v = int(raw_txt, 16) if sc == 1.0 else int(round(float(raw_txt) / sc))
                self.buf[addr] = max(0, min(255, v))
            else:
                v = int(round(float(raw_txt) / sc))
                struct.pack_into("<H" if dt == 1 else ">H", self.buf, addr, max(0, min(65535, v)))
            self._render(); self._update_stats()
        except Exception:
            self._render()

    def _update_stats(self):
        if not self.buf: return
        crc32 = zlib.crc32(self.buf) & 0xFFFFFFFF
        sum16 = sum(self.buf) & 0xFFFF
        diffs = sum(1 for a, b in zip(self.orig, self.buf) if a != b)
        self.csum.setText(f"CRC32: 0x{crc32:08X} | Sum16: 0x{sum16:04X}")
        self.diff_lbl.setText(f"Modified Bytes: {diffs}")
