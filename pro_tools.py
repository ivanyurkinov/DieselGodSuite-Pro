import os, time, csv, sqlite3
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem, QLabel, QTabWidget, QComboBox, QMessageBox, QFileDialog
from PySide6.QtCore import QThread, Signal

ECUS = [(0x7E0,0x7E8,"Engine ECM"),(0x7E1,0x7E9,"Transmission TCM"),(0x7E2,0x7EA,"ABS / Chassis"),(0x7E3,0x7EB,"Instrument / IPC"),(0x7E4,0x7EC,"Body / BCM"),(0x7E5,0x7ED,"Aftertreatment"),(0x7E6,0x7EE,"Transfer Case / AWD"),(0x7E7,0x7EF,"Aux / HVAC")]
J1939_SA = {0x00:"Engine #1",0x01:"Engine #2",0x03:"Transmission #1",0x0B:"Brakes / ABS",0x0F:"Retarder",0x17:"Instrument Cluster",0x19:"Passenger-Operator Climate",0x21:"Body Controller",0x27:"Management Computer",0x3D:"Exhaust Emission / DEF",0xF9:"Off-Board Diag Tool"}

class TopologyWorker(QThread):
    found = Signal(str, str, str, str)
    status = Signal(str)
    done = Signal()
    def __init__(self, bus_fn):
        super().__init__(); self.bus_fn = bus_fn
    def run(self):
        bus = self.bus_fn()
        if not bus:
            self.status.emit("⚠️ Not connected to CAN! Click Connect first (or use Tab 6 for ALDL).")
            self.done.emit(); return
        import can
        rx_bus = None
        try:
            ch = getattr(bus, "channel", None) or "can0"
            rx_bus = can.interface.Bus(channel=ch, interface="socketcan")
        except Exception:
            rx_bus = bus
        hits = set()
        self.status.emit("🔍 Step 1/2: Sweeping J1939 29-bit modules (Address Claim & DM1)...")
        try:
            for pgn in ([0x00, 0xEE, 0x00], [0xCA, 0xFE, 0x00]):
                bus.send(can.Message(arbitration_id=0x18EA00F9, data=pgn, is_extended_id=True))
                t0 = time.time()
                while time.time() - t0 < 0.45:
                    m = rx_bus.recv(0.05)
                    if m and m.is_extended_id:
                        sa = m.arbitration_id & 0xFF
                        pgn_rx = (m.arbitration_id >> 8) & 0xFFFF
                        if sa != 0xF9 and sa not in hits:
                            hits.add(sa)
                            nm = J1939_SA.get(sa, f"J1939 Module SA 0x{sa:02X}")
                            self.found.emit(f"J1939 SA 0x{sa:02X}", nm, "ONLINE", f"PGN 0x{pgn_rx:04X}: {m.data.hex(' ').upper()}")
        except Exception as e:
            self.status.emit(f"⚠️ CAN TX Error (check bus short / termination): {e}")
            if rx_bus is not bus: rx_bus.shutdown()
            self.done.emit(); return

        self.status.emit("🔍 Step 2/2: Sweeping 11-bit OBD-II / UDS modules (0x7E0–0x7E7)...")
        probes = [[0x02,0x01,0x00,0,0,0,0,0], [0x02,0x10,0x03,0,0,0,0,0], [0x03,0x22,0xF1,0x90,0,0,0,0]]
        for tx, rx, name in ECUS:
            for pr in probes:
                if rx in hits: break
                try:
                    bus.send(can.Message(arbitration_id=tx, data=pr, is_extended_id=False))
                    t0 = time.time()
                    while time.time() - t0 < 0.12:
                        m = rx_bus.recv(0.03)
                        if m and not m.is_extended_id and m.arbitration_id == rx:
                            hits.add(rx)
                            raw = bytes(m.data[3:]).decode("ascii", errors="ignore").strip() if pr[1] == 0x22 else ""
                            self.found.emit(f"0x{tx:X} / 0x{rx:X}", name, "ONLINE", raw or m.data.hex(" ").upper())
                            break
                except Exception: pass
        if rx_bus is not bus:
            try: rx_bus.shutdown()
            except Exception: pass
        if hits:
            self.status.emit(f"✅ Scan complete: {len(hits)} module(s) responded.")
        else:
            self.status.emit("⚠️ 0 modules responded. Check: 1) Key ON  2) Baud rate (250k vs 500k)  3) Harness short/termination.")
        self.done.emit()

class ProToolsTab(QTabWidget):
    def __init__(self, get_bus_fn, db_path):
        super().__init__(); self.get_bus = get_bus_fn; self.db_path = db_path; self.prev_frames = {}; self.masked = set()
        self._build_topo(); self._build_sniffer(); self._build_wizard()

    def _build_topo(self):
        w = QWidget(); l = QVBoxLayout(w); h = QHBoxLayout()
        b1 = QPushButton("🔍 Scan Vehicle Modules"); b2 = QPushButton("Export CSV Health Report")
        b1.clicked.connect(self.run_scan); b2.clicked.connect(self.export_report)
        h.addWidget(b1); h.addWidget(b2); l.addLayout(h)
        self.t_stat = QLabel("Ready — Connect to CAN bus, then tap Scan Vehicle Modules."); self.t_stat.setStyleSheet("color:#58A6FF;font-weight:bold;padding:4px")
        l.addWidget(self.t_stat)
        self.t_tbl = QTableWidget(0, 4); self.t_tbl.setHorizontalHeaderLabels(["TX/RX or SA", "Module", "Status", "VIN / Response"])
        l.addWidget(self.t_tbl); self.addTab(w, "1. Module Topology")

    def run_scan(self):
        self.t_tbl.setRowCount(0); self.worker = TopologyWorker(self.get_bus)
        self.worker.status.connect(self.t_stat.setText)
        self.worker.found.connect(lambda a,b,c,d: self._add_row(self.t_tbl, [a,b,c,d]))
        self.worker.start()

    def export_report(self):
        fn, _ = QFileDialog.getSaveFileName(self, "Save Health Report", os.path.expanduser("~/Desktop/HealthReport.csv"), "CSV (*.csv)")
        if not fn: return
        with open(fn, "w", newline="") as f:
            wr = csv.writer(f); wr.writerow(["TX/RX", "Module", "Status", "VIN/Info"])
            for r in range(self.t_tbl.rowCount()):
                wr.writerow([self.t_tbl.item(r, c).text() for c in range(4)])
        QMessageBox.information(self, "Saved", f"Health report exported to {fn}")

    def _build_sniffer(self):
        w = QWidget(); l = QVBoxLayout(w); h = QHBoxLayout()
        b1 = QPushButton("Mask Idle Noise"); b2 = QPushButton("Reset Mask")
        b1.clicked.connect(lambda: self.masked.update(self.prev_frames.keys()))
        b2.clicked.connect(self.masked.clear); h.addWidget(b1); h.addWidget(b2); l.addLayout(h)
        self.s_tbl = QTableWidget(0, 3); self.s_tbl.setHorizontalHeaderLabels(["CAN ID", "Hex Data", "Changed Bytes"])
        l.addWidget(self.s_tbl); self.addTab(w, "2. Change-Finder Sniffer")

    def on_frame(self, arb_id, data):
        if arb_id in self.masked: return
        old = self.prev_frames.get(arb_id); self.prev_frames[arb_id] = data
        diff = "NEW" if old is None else " ".join(f"B{i}" for i,(a,b) in enumerate(zip(old,data)) if a!=b)
        if not diff: return
        self._add_row(self.s_tbl, [f"0x{arb_id:X}", data.hex(" ").upper(), diff])
        if self.s_tbl.rowCount() > 120: self.s_tbl.removeRow(0)

    def _build_wizard(self):
        w = QWidget(); l = QVBoxLayout(w); self.cmb = QComboBox()
        with sqlite3.connect(self.db_path) as c:
            self.routines = c.execute("SELECT name, tx_id, payload_hex, notes FROM uds_routines").fetchall()
        for r in self.routines: self.cmb.addItem(f"{r[0]} ({r[1]})")
        self.lbl = QLabel(self.routines[0][3] if self.routines else "")
        self.cmb.currentIndexChanged.connect(lambda i: self.lbl.setText(self.routines[i][3]))
        btn = QPushButton("Execute Guided Routine (Auto 10 03 + 3E 00)"); btn.clicked.connect(self.exec_routine)
        l.addWidget(self.cmb); l.addWidget(self.lbl); l.addWidget(btn); self.addTab(w, "3. Guided Actuators")

    def exec_routine(self):
        bus = self.get_bus()
        if not bus or not self.routines: QMessageBox.warning(self, "Offline", "Connect CAN bus first."); return
        import can; r = self.routines[self.cmb.currentIndex()]; tx = int(r[1], 16)
        bus.send(can.Message(arbitration_id=tx, data=[0x02,0x10,0x03,0,0,0,0,0], is_extended_id=False))
        time.sleep(0.05)
        bus.send(can.Message(arbitration_id=tx, data=bytes.fromhex(r[2]), is_extended_id=False))
        QMessageBox.information(self, "Sent", f"Executed: {r[0]}\nPayload: {r[2]}")

    def _add_row(self, tbl, vals):
        r = tbl.rowCount(); tbl.insertRow(r)
        for i, v in enumerate(vals): tbl.setItem(r, i, QTableWidgetItem(str(v)))
