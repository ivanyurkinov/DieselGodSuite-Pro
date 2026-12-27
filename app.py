from ai_assistant import analyze_part_image
from camera_tab import InspectionCamTab
from cal_workbench import CalWorkbenchTab
from voice_hook import marvin_say, marvin_listen
from nav_router import SuiteHierarchyBar, LegacyMultiMakePanel
from gm_aldl import GMALDLClient
from pro_tools import ProToolsTab
import json
import json
import sys, os, csv, socket, struct, subprocess, threading, time, sqlite3
import can, serial, cantools
from PySide6.QtCore import Qt, QTimer, QObject, Signal
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QComboBox, QLineEdit, QTabWidget, QTableWidget, QTableWidgetItem,
    QTextEdit, QFileDialog, QGridLayout, QCheckBox, QHeaderView, QMessageBox, QDialog)

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diag.db")
SPNS = [(190,"Engine Speed","RPM","Crankshaft speed"),(110,"Coolant Temp","C","Jacket water temp"),
    (100,"Oil Pressure","kPa","Main oil gallery"),(94,"Fuel Pressure","kPa","Lift pump supply"),
    (157,"Rail Pressure","MPa","Common rail fuel"),(102,"Boost Pressure","kPa","Intake manifold"),
    (168,"Battery Voltage","V","Switched ECM power"),(3226,"Outlet NOx","ppm","SCR outlet NOx"),
    (3251,"DPF Delta-P","kPa","DPF soot differential"),(1761,"DEF Level","%","DEF tank sender")]
FMIS = [(0,"Above Normal - Severe"),(1,"Below Normal - Severe"),(2,"Erratic/Intermittent"),
    (3,"Shorted High"),(4,"Shorted Low"),(5,"Open Circuit"),(6,"Grounded Circuit"),
    (7,"Mechanical Not Responding"),(9,"CAN Timeout"),(12,"Bad Device"),(31,"Condition Exists")]
DTCS = [("P0087","Generic","Rail Pressure Low","Check lift pump, relief valve, SCV."),
    ("P0088","Generic","Rail Pressure High","Check rail sensor bias, regulator."),
    ("P0299","Generic","Turbo Underboost","Check VGT linkage, CAC boots, MAP."),
    ("P20EE","Generic","SCR NOx Efficiency Low","Test DEF dosing and NOx sensors."),
    ("P2463","Generic","DPF Soot Restriction","Check delta-P tubes before regen."),
    ("U0100","Generic","Lost Comm With ECM","Verify 60 ohms across CAN-H/L.")]
class DiagnosticDB:
    def __init__(self): pass
    def lookup(self, spn, fmi):
        with sqlite3.connect(DB) as c:
            sr = c.execute("SELECT description, probable_causes || ' | ' || service_action FROM fault_codes WHERE code=?", (f"SPN {spn}",)).fetchone()
            fr = c.execute("SELECT description, action FROM j1939_fmi WHERE fmi=?", (fmi,)).fetchone()
            return (sr[0] if sr else f"SPN {spn}", fr[0] if fr else f"FMI {fmi}", (sr[1] if sr else "") + (" | " + fr[1] if fr else ""))
    def search(self, q):
        t = q.strip()
        with sqlite3.connect(DB) as c:
            if any(k in t.upper() for k in ("GM","FORD","CHRYSLER","4L80","4L60","ALDL","OBD-I")):
                rows = c.execute(
                    "SELECT code, system, title, description FROM obd1_codes WHERE code LIKE ? OR title LIKE ? OR description LIKE ? LIMIT 100",
                    (f"%{t}%", f"%{t}%", f"%{t}%"),
                ).fetchall()
                if rows:
                    return rows
            if not t:
                return list(c.execute("SELECT code, manufacturer, description, probable_causes || ' ' || service_action FROM fault_codes LIMIT 100"))
            out = list(c.execute("SELECT code, manufacturer, description, probable_causes || ' ' || service_action FROM fault_fts WHERE fault_fts MATCH ? LIMIT 150", (f'"{t}"*',)))
            if not out:
                lk = f"%{t}%"
                out = list(c.execute("SELECT code, manufacturer, description, probable_causes || ' ' || service_action FROM fault_codes WHERE code LIKE ? OR description LIKE ? LIMIT 150", (lk, lk)))
            for r in c.execute("SELECT printf('0x%X', can_id), source_dbc, signal_name || ' (' || unit || ')', 'bit ' || start_bit || ' len ' || length FROM can_signals WHERE signal_name LIKE ? LIMIT 50", (f"%{t}%",)):
                out.append(r)
        return out
    def import_csv(self, path):
        cnt = 0
        with open(path, newline="", encoding="utf-8-sig") as f, sqlite3.connect(DB) as c:
            for r in csv.DictReader(f):
                if r.get("code","").strip():
                    c.execute("INSERT INTO fault_codes VALUES(NULL,'OBD2','CSV',?,?,?,?,?)", (r["code"].strip(), r.get("oem","OEM").strip(), r.get("description","").strip(), r.get("service_notes","").strip(), ""))
                    cnt += 1
            c.execute("INSERT INTO fault_fts(fault_fts) VALUES('rebuild')")
        return cnt
def decode_j1939(pgn, d):
    out = {}
    if len(d) < 8: return out
    if pgn == 61444:
        r = struct.unpack_from("<H", d, 3)[0]
        if r != 0xFFFF: out["Engine RPM"] = f"{r*0.125:.1f} rpm"
        if d[2] != 0xFF: out["Actual Torque"] = f"{d[2]-125} %"
    elif pgn == 61443 and d[1] != 0xFF: out["Throttle Pedal"] = f"{d[1]*0.4:.1f} %"
    elif pgn == 65262:
        if d[0] != 0xFF: out["Coolant Temp"] = f"{d[0]-40} C"
        if d[1] != 0xFF: out["Fuel Temp"] = f"{d[1]-40} C"
    elif pgn == 65263:
        if d[0] != 0xFF: out["Fuel Pressure"] = f"{d[0]*4} kPa"
        if d[3] != 0xFF: out["Oil Pressure"] = f"{d[3]*4} kPa"
    elif pgn == 65270:
        if d[1] != 0xFF: out["Boost Pressure"] = f"{d[1]*2} kPa"
        if d[2] != 0xFF: out["Intake Temp"] = f"{d[2]-40} C"
    elif pgn == 65271 and struct.unpack_from('<H', d, 4)[0] != 0xFFFF:
        out["Battery Voltage"] = f"{struct.unpack_from('<H', d, 4)[0]*0.05:.2f} V"
    elif pgn == 65266 and struct.unpack_from('<H', d, 0)[0] != 0xFFFF:
        out["Fuel Rate"] = f"{struct.unpack_from('<H', d, 0)[0]*0.05:.1f} L/h"
    elif pgn == 65253 and struct.unpack_from('<I', d, 0)[0] != 0xFFFFFFFF:
        out["Engine Hours"] = f"{struct.unpack_from('<I', d, 0)[0]*0.05:.1f} hrs"
    elif pgn == 65272 and struct.unpack_from('<H', d, 4)[0] != 0xFFFF:
        out["Trans Oil Temp"] = f"{struct.unpack_from('<H', d, 4)[0]*0.03125-273:.1f} C"
    return out

class BusWorker(QObject):
    rx = Signal(str,str,str,str); telem = Signal(dict); fault = Signal(int,int,int); stat = Signal(str)
    def __init__(self):
        super().__init__(); self.run = False; self.bus = self.elm = self.kl = self.aldl = self.dbc = None; self.logs = []
    def up_slcan(self, port="/dev/ttyACM0", br=250000, ifc="can0"):
        flg = {125000:"-s4",250000:"-s5",500000:"-s6",1000000:"-s8"}.get(br,"-s5")
        for c in [["sudo","pkill","-f",f"slcand.*{ifc}"],["sudo","slcand","-o","-c",flg,port,ifc],["sudo","ip","link","set","up",ifc]]: subprocess.run(c,check=False)

    def start_can(self, ch="can0", fd=False):
        self.stop()
        try:
            self.bus = can.interface.Bus(channel=ch, interface="socketcan", fd=fd); self.run = True
            self.stat.emit(f"Connected: SocketCAN ({ch}, FD={fd})")
            threading.Thread(target=self._can_loop, daemon=True).start()
        except Exception as e: self.stat.emit(f"CAN Error: {e}")

    def start_elm(self, host="192.168.0.10", port=35000):
        self.stop()
        try:
            self.elm = socket.create_connection((host, port), timeout=5); self.run = True
            self.stat.emit(f"Connected: ELM327 ({host}:{port})")
            threading.Thread(target=self._elm_loop, daemon=True).start()
        except Exception as e: self.stat.emit(f"ELM Error: {e}")
    def start_kl(self, port="/dev/diag_kline", baud=10400):
        self.stop()
        try:
            self.kl = serial.Serial(port, baudrate=baud, timeout=0.5); self.run = True
            self.stat.emit(f"Connected: FTDI K-Line ({port})")
            threading.Thread(target=self._kl_loop, daemon=True).start()
        except Exception as e: self.stat.emit(f"K-Line Error: {e}")

    def stop(self):
        self.run = False
        for o in (self.bus, self.elm, self.kl):
            if o:
                try: o.shutdown() if hasattr(o,"shutdown") else o.close()
                except Exception: pass
        if self.aldl:
            try: self.aldl.disconnect()
            except Exception: pass
        self.bus = self.elm = self.kl = self.aldl = None; self.stat.emit("Disconnected")

    def start_aldl(self, mode_type="4L80E", port="/dev/diag_kline"):
        self.stop()
        try:
            self.aldl = GMALDLClient(port=port, baudrate=8192)
            self.aldl.connect()
            self.run = True
            self.stat.emit(f"Connected: GM OBD-I ALDL {mode_type} (8192 baud @ {port})")
            threading.Thread(target=self._aldl_loop, args=(mode_type,), daemon=True).start()
        except Exception as e:
            self.stat.emit(f"ALDL Error: {e}")

    def _aldl_loop(self, mode_type):
        dev_id = 0xF2 if mode_type == "4L80E" else 0xF4
        while self.run and self.aldl:
            try:
                raw_bytes = self.aldl.request_mode(device_id=dev_id, mode=0x01, msg_id=0x00)
                ts = f"{time.time():.3f}"
                if raw_bytes:
                    raw_hex = raw_bytes.hex(" ").upper()
                    dec = (
                        self.aldl.decode_4l80e_stream(raw_bytes)
                        if mode_type == "4L80E"
                        else self.aldl.decode_57_4l60e_stream(raw_bytes)
                    )
                    tl = {}
                    info = f"ALDL {mode_type}"
                    if dec and "note" not in dec:
                        if mode_type == "4L80E":
                            tl = {
                                "Throttle Pedal": f"{dec['tps_volts']} V ({dec['tps_pct']}%)",
                                "Trans Oil Temp": f"{dec['trans_temp_f']} °F",
                                "Engine RPM": f"{dec['input_rpm']} ISS / {dec['output_rpm']} OSS",
                            }
                            info = f"Gear:{dec['commanded_gear']} TCC:{'LOCK' if dec['tcc_locked'] else 'OPEN'} TPS:{dec['tps_volts']}V"
                        else:
                            tl = {
                                "Engine RPM": f"{dec['rpm']} rpm",
                                "Coolant Temp": f"{dec['coolant_f']} °F",
                                "Throttle Pedal": f"{dec['tps_volts']} V",
                                "Boost Pressure": f"{dec['map_kpa']} kPa MAP",
                                "Trans Oil Temp": f"{dec['trans_temp_f']} °F",
                            }
                            info = f"RPM:{dec['rpm']} CLT:{dec['coolant_f']}F TPS:{dec['tps_volts']}V"
                    if tl:
                        self.telem.emit(tl)
                    self._rec(f"{ts}|0x{dev_id:02X}|{info}|{raw_hex}")
                    self.rx.emit(ts, f"0x{dev_id:02X}", info, raw_hex)
            except Exception as e:
                self.stat.emit(f"ALDL Stream Err: {e}")
                break
            time.sleep(0.25)

    def send(self, aid, dat, ext=True, fd=False):
        if not self.bus: return False
        try: self.bus.send(can.Message(arbitration_id=aid, data=dat, is_extended_id=ext, is_fd=fd)); return True
        except Exception as e: self.stat.emit(f"TX Err: {e}"); return False
    def _rec(self, l):
        self.logs.append(l)
        if len(self.logs) > 120: self.logs.pop(0)

    def _can_loop(self):
        while self.run and self.bus:
            m = self.bus.recv(0.5)
            if not m: continue
            ts, raw = f"{m.timestamp:.3f}", m.data.hex(" ").upper()
            idh = f"0x{m.arbitration_id:08X}" if m.is_extended_id else f"0x{m.arbitration_id:03X}"
            inf, tl = ("CAN-FD" if m.is_fd else ("29-bit" if m.is_extended_id else "11-bit")), {}
            if self.dbc:
                try: tl.update({k: str(v) for k, v in self.dbc.decode_message(m.arbitration_id, m.data).items()}); inf += " [DBC]"
                except Exception: pass
            if m.is_extended_id:
                pgn = (m.arbitration_id >> 8) & 0x3FFFF
                if ((pgn >> 8) & 0xFF) < 240: pgn &= 0x3FF00
                inf += f" PGN:{pgn} SA:0x{m.arbitration_id & 0xFF:02X}"; tl.update(decode_j1939(pgn, bytes(m.data)))
                if pgn == 65226 and len(m.data) >= 6:
                    spn = m.data[2] | (m.data[3] << 8) | ((m.data[4] & 0xE0) << 11)
                    if spn > 0: self.fault.emit(spn, m.data[4] & 0x1F, m.data[5] & 0x7F)
            if tl: self.telem.emit(tl)
            self._rec(f"{ts}|{idh}|{inf}|{raw}"); self.rx.emit(ts, idh, inf, raw)
    def _elm_loop(self):
        cr = chr(13).encode()
        for c in [b"ATZ"+cr, b"ATE0"+cr, b"ATL0"+cr, b"ATH1"+cr, b"ATSP0"+cr, b"ATMA"+cr]:
            if not self.run: return
            self.elm.sendall(c); time.sleep(0.25)
        buf = ""
        while self.run and self.elm:
            try:
                ch = self.elm.recv(512).decode(errors="ignore")
                if not ch: break
                buf += ch
                while chr(13) in buf:
                    ln, buf = buf.split(chr(13), 1); ln = ln.strip()
                    if ln and ln != ">": ts = f"{time.time():.3f}"; self._rec(f"{ts}|ELM|{ln}"); self.rx.emit(ts,"ELM","CAN",ln)
            except Exception: break

    def _kl_loop(self):
        while self.run and self.kl:
            d = self.kl.read(64)
            if d: ts = f"{time.time():.3f}"; raw = d.hex(" ").upper(); self._rec(f"{ts}|KL|{raw}"); self.rx.emit(ts,"KLINE","KWP",raw)
def is_online():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(2.0)
            s.connect(("8.8.8.8", 53))
        return True
    except OSError: return False

def ask_ai(key, q, logs, faults):
    from ai_fallback import ask_engineer
    has_data = bool(logs or faults)
    bus_state = (
        f"ACTIVE FAULTS: {faults[-8:]}\nRECENT BUS FRAMES ({len(logs)} total): {logs[-25:]}"
        if has_data else
        "NO BUS DATA RECEIVED (0 frames, 0 faults). Do NOT invent 60-ohm, J1939, or CAN readings. Tell the user no packets were captured and check wiring/baud rate."
    )
    full_q = f"[TELEMETRY STATE]\n{bus_state}\n\n[TECHNICIAN QUERY]\n{q}"
    return ask_engineer(full_q, api_key=key)

CSS = "QWidget{background:#12151A;color:#E6EDF3;font-size:14px}QPushButton{background:#1F6FEB;color:#fff;border-radius:6px;padding:10px;font-weight:bold}QPushButton#r{background:#DA3633}QPushButton#s{background:#21262D;border:1px solid #30363D}QLineEdit,QComboBox,QTextEdit{background:#0D1117;border:1px solid #30363D;border-radius:5px;padding:8px}QTabBar::tab{background:#161B22;padding:12px 18px;font-weight:bold}QTabBar::tab:selected{background:#1F6FEB}QTableWidget{background:#0D1117;gridline-color:#21262D}"
class MainWindow(QMainWindow):
    ai_res = Signal(str)
    upd_res = Signal(bool, str, str)
    mic_res = Signal(str)
    def __init__(self):
        super().__init__(); self.setWindowTitle("DieselGodSuite"); self.resize(1280, 800)
        self.db = DiagnosticDB(); self.w = BusWorker(); self.cards = {}; self.faults = []
        cw = QWidget(); self.setCentralWidget(cw); root = QVBoxLayout(cw); bar = QHBoxLayout()
        self.adp = QComboBox(); self.adp.addItems(["Jhoinrch CANable 2.0 (SLCAN /dev/ttyACM0)","Native SocketCAN (can0)","ELM327 Wi-Fi","VAG-COM FTDI K-Line","GM OBD-I ALDL - 4L80E TCM (8192)","GM OBD-I ALDL - 5.7L + 4L60E (8192)"])
        self.br = QComboBox(); self.br.addItems(["250000","500000","125000","1000000"]); self.fd = QCheckBox("CAN-FD")
        bc = QPushButton("Connect"); bc.clicked.connect(self._conn); bscn = QPushButton("🔍 Scan Vehicle"); bscn.clicked.connect(lambda: (self.tabs.setCurrentWidget(self.pro), self.pro.setCurrentIndex(0), self.pro.run_scan())); bd = QPushButton("Disconnect"); bd.setObjectName("r"); bd.clicked.connect(self.w.stop)
        bn2k = QPushButton("⚓ Marine N2K"); bn2k.setObjectName("s"); bn2k.clicked.connect(lambda: (self.adp.setCurrentIndex(0), self.br.setCurrentText("250000"), self.fd.setChecked(False), self._conn()))
        self.bdg = QLabel("Net...")
        self.bupd = QPushButton("🔄 v2026.12.27"); self.bupd.setObjectName("s"); self.bupd.clicked.connect(self._chk_upd)
        self.bfb = QPushButton("💬 Feedback"); self.bfb.setObjectName("s"); self.bfb.clicked.connect(self._open_fb)
        [bar.addWidget(x) for x in (self.adp, self.br, self.fd, bc, bscn, bn2k, bd, self.bupd, self.bfb, self.bdg)]; root.addLayout(bar)
        self.nav = SuiteHierarchyBar(); self.nav.route_changed.connect((lambda pr, sy: (self.tabs.setCurrentWidget(self.leg), self.leg.set_system(sy)) if any(k in sy.lower() for k in ('chrysler','renix','ford')) else (self.tabs.setCurrentIndex(4) if ('uds' in sy.lower() or 'sniffer' in sy.lower()) else self.tabs.setCurrentIndex(0)))); root.insertWidget(0, self.nav)
        self.tabs = QTabWidget(); root.addWidget(self.tabs)
        self.leg = LegacyMultiMakePanel(); self.tabs.addTab(self.leg, '6. OBD-I Multi')
        t1 = QWidget(); l1 = QVBoxLayout(t1); gb = QHBoxLayout(); self.gpick = QComboBox(); self.gpick.setEditable(True)
        self.gpick.addItems(["Engine RPM","Coolant Temp","Oil Pressure","Boost Pressure","Battery Voltage","Actual Torque","Throttle Pedal","Fuel Pressure","Fuel Temp","Intake Temp","Fuel Rate","Engine Hours","Trans Oil Temp","Raw Water Temp","EGT","Rail Pressure","Sea Speed (kts)","Trim/Tilt (%)","Water Depth (ft)","Rudder Angle","Fuel Level (%)"])
        ba = QPushButton("+ Add Gauge"); ba.clicked.connect(lambda: self._add_g(self.gpick.currentText()))
        brg = QPushButton("- Remove"); brg.setObjectName("r"); brg.clicked.connect(lambda: self._rem_g(self.gpick.currentText()))
        self.brec = QPushButton("⏺ Record CSV"); self.brec.setCheckable(True); self.brec.toggled.connect(self._rec_tog); self._csv_f = None; self._live = {}
        [gb.addWidget(x) for x in (QLabel("Gauge:"), self.gpick, ba, brg)]; l1.addLayout(gb)
        lb = QHBoxLayout(); bclr = QPushButton("🧹 Clear Feed"); bclr.setObjectName("s"); bclr.clicked.connect(lambda: self.tbl.setRowCount(0))
        bcpn = QPushButton("🗺 Chartplotter"); bcpn.setObjectName("s"); bcpn.clicked.connect(lambda: subprocess.Popen(["opencpn"], start_new_session=True))
        [lb.addWidget(x) for x in (self.brec, bclr, bcpn)]; l1.addLayout(lb); g = QGridLayout(); self.grid = g; self._load_g()
        l1.addLayout(g); self.tbl = QTableWidget(0, 4); self.tbl.setEditTriggers(QTableWidget.NoEditTriggers); self.tbl.setHorizontalHeaderLabels(["Time","ID","PGN/Info","Hex"]); self.tbl.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); l1.addWidget(self.tbl); self.tabs.addTab(t1, "1. Live")
        t2 = QWidget(); l2 = QVBoxLayout(t2); sb = QHBoxLayout(); self.qin = QLineEdit(); self.qin.setPlaceholderText("Search SPN or DTC...")
        bs = QPushButton("Search"); bs.clicked.connect(self._srch); bdbc = QPushButton("Load .DBC"); bdbc.clicked.connect(self._ldbc); bcsv = QPushButton("Load .CSV"); bcsv.clicked.connect(self._lcsv); bdb = QPushButton("☁️ Sync & Rebuild DB"); bdb.clicked.connect(self._rebuild_db); btxl = QPushButton("⚡ Load to Bidirectional"); btxl.clicked.connect(self._load_to_tx)
        [sb.addWidget(x) for x in (self.qin, bs, bdbc, bcsv, bdb, btxl)]; l2.addLayout(sb)
        fb = QHBoxLayout()
        for lbl, term in [("PINOUTS","PINOUT"),("NMEA 2000","PGN-12"),("J1939 SPN","SPN"),("BUS CHECK","BUS-CHECK"),("OBD-I CODES","OBD-I"),("ALL","")]:
            btn = QPushButton(lbl); btn.setObjectName("s"); btn.setMinimumHeight(44)
            btn.clicked.connect(lambda _, q=term: (self.qin.setText(q), self._srch()))
            fb.addWidget(btn)
        l2.addLayout(fb)
        self.dtbl = QTableWidget(0, 4); self.dtbl.setEditTriggers(QTableWidget.NoEditTriggers); self.dtbl.setSelectionBehavior(QTableWidget.SelectRows); self.dtbl.setWordWrap(True)
        self.dtbl.setHorizontalHeaderLabels(["Code","OEM","Description","Notes"])
        hdr = self.dtbl.horizontalHeader(); hdr.setSectionResizeMode(QHeaderView.Stretch); hdr.setSectionResizeMode(0, QHeaderView.Fixed); hdr.setSectionResizeMode(1, QHeaderView.Fixed)
        self.dtbl.setColumnWidth(0, 155); self.dtbl.setColumnWidth(1, 115)
        self.dtbl.itemSelectionChanged.connect(self._show_detail)
        self.ddetail = QTextEdit(); self.ddetail.setReadOnly(True); self.ddetail.setMaximumHeight(210); self.ddetail.setStyleSheet("font-family:monospace;font-size:13px;background:#0D1117;border:1px solid #30363D;padding:8px")
        self.ddetail.setPlaceholderText("Tap any row above to view full notes & connector pinout diagram...")
        l2.addWidget(self.dtbl, 3); l2.addWidget(self.ddetail, 2); self.tabs.addTab(t2, "2. Faults & DB")
        t3 = QWidget(); l3 = QVBoxLayout(t3); pb = QHBoxLayout()
        for nm, aid, hx, ex in [("Req DM1",0x18EA00F9,"CA FE 00",True),("UDS 10 03",0x7DF,"02 10 03 00 00 00 00 00",False),("Clear DTC",0x7DF,"04 14 FF FF FF 00 00 00",False)]:
            b = QPushButton(nm); b.clicked.connect(lambda _, a=aid, h=hx, e=ex: (self.tid.setText(f"{a:X}"), self.tdt.setText(h), self.tex.setChecked(e))); pb.addWidget(b)
        l3.addLayout(pb); tb = QHBoxLayout(); self.tid = QLineEdit("18EA00F9"); self.tdt = QLineEdit("CA FE 00"); self.tex = QCheckBox("29-bit"); self.tex.setChecked(True); btx = QPushButton("Send"); btx.clicked.connect(self._tx)
        [tb.addWidget(x) for x in (QLabel("ID:"), self.tid, QLabel("Data:"), self.tdt, self.tex, btx)]; l3.addLayout(tb); self.tlog = QTextEdit(); self.tlog.setReadOnly(True); l3.addWidget(self.tlog); self.tabs.addTab(t3, "3. Bidirectional")
        t4 = QWidget(); l4 = QVBoxLayout(t4); self.kin = QLineEdit(); self.kin.setEchoMode(QLineEdit.Password); self.kin.setText(open(os.path.expanduser('~/.gemini_key')).read().strip() if os.path.exists(os.path.expanduser('~/.gemini_key')) else ""); self.kin.textChanged.connect(lambda s: open(os.path.expanduser('~/.gemini_key'),"w").write(s.strip())); self.kin.setPlaceholderText("GEMINI_API_KEY...")
        l4.addWidget(self.kin); self.aout = QTextEdit(); self.aout.setReadOnly(True); l4.addWidget(self.aout)
        ab = QHBoxLayout(); self.ain = QLineEdit(); self.ain.setPlaceholderText("Ask AI about live bus..."); bai = QPushButton("Ask AI"); bai.clicked.connect(self._ask); self.bmic = QPushButton("🎙 Listen (8s)"); self.bmic.clicked.connect(self._mic); self.bsb = QPushButton("⏸ Stand By"); self.bsb.setCheckable(True); self.bsb.toggled.connect(self._sb); self.bread = QPushButton("🔊 Read Live Data"); self.bread.clicked.connect(self._speak_live); ab.addWidget(self.bmic); ab.addWidget(self.bsb); ab.addWidget(self.bread)
        ab.addWidget(self.ain); ab.addWidget(bai); l4.addLayout(ab); self.tabs.addTab(t4, "4. AI Agent"); self.pro = ProToolsTab(lambda: getattr(self.w, "bus", None), DB); self.tabs.addTab(self.pro, "5. Pro Suite"); self.cal = CalWorkbenchTab(); self.tabs.addTab(self.cal, "7. Calibration"); self.cam = InspectionCamTab(); self.tabs.addTab(self.cam, "8. Inspection Cam"); self.cam.identify_requested.connect(self._id_part)
        self.ai_res.connect(self._on_ai); self.mic_res.connect(self._on_mic); self.w.rx.connect(self._rx); self.w.telem.connect(self._tl); self.w.fault.connect(self._flt); self.w.stat.connect(self.statusBar().showMessage)
        self.upd_res.connect(self._on_upd); self._hb_sent = False
        self.tm = QTimer(self); self.tm.timeout.connect(self._net); self.tm.start(5000); self._net(); self._srch(); self._chk_upd(silent=True)

    def _load_g(self):
        cfg = os.path.join(os.path.dirname(DB), "dashboard.json")
        names = json.load(open(cfg)) if os.path.exists(cfg) else ["Engine RPM","Coolant Temp","Oil Pressure","Boost Pressure","Battery Voltage","Actual Torque"]
        for i, n in enumerate(names):
            lb = QLabel(f"{n}: ---"); lb.setAlignment(Qt.AlignCenter); lb.setStyleSheet("background:#161B22;border:1px solid #30363D;padding:12px;font-weight:bold")
            self.grid.addWidget(lb, i//3, i%3); self.cards[n] = lb

    def _save_g(self):
        json.dump(list(self.cards.keys()), open(os.path.join(os.path.dirname(DB), "dashboard.json"), "w"))

    def _add_g(self, n):
        n = n.strip()
        if not n or n in self.cards: return
        i = len(self.cards); lb = QLabel(f"{n}: ---"); lb.setAlignment(Qt.AlignCenter); lb.setStyleSheet("background:#161B22;border:1px solid #30363D;padding:12px;font-weight:bold")
        self.grid.addWidget(lb, i//3, i%3); self.cards[n] = lb; self._save_g()

    def _rem_g(self, n):
        n = n.strip()
        if n in self.cards:
            self.cards[n].deleteLater(); del self.cards[n]; self._save_g()

    def _net(self):
        on = is_online(); self.bdg.setText("ONLINE" if on else "OFFLINE"); self.bdg.setStyleSheet(f"padding:6px;background:{'#238636' if on else '#9E6A03'};font-weight:bold")
        if on and not getattr(self, "_hb_sent", False):
            self._hb_sent = True
            from updater_feedback import send_telemetry_or_feedback
            send_telemetry_or_feedback("heartbeat")

    def _conn(self):
        i, br, fd = self.adp.currentIndex(), int(self.br.currentText()), self.fd.isChecked()
        if i == 0: self.w.up_slcan("/dev/ttyACM0", br, "can0"); self.w.start_can("can0", fd)
        elif i == 1: self.w.start_can("can0", fd)
        elif i == 2: self.w.start_elm()
        elif i == 3: self.w.start_kl()
        elif i == 4: self.w.start_aldl("4L80E", "/dev/diag_kline")
        else: self.w.start_aldl("57_4L60E", "/dev/diag_kline")
    def _rx(self, ts, idh, inf, raw):
        if self.tbl.rowCount() > 200: self.tbl.removeRow(0)
        r = self.tbl.rowCount(); self.tbl.insertRow(r)
        for c, v in enumerate((ts, idh, inf, raw)): self.tbl.setItem(r, c, QTableWidgetItem(v))
        self.tbl.scrollToBottom()
        try:
            aid, b = int(idh, 16), bytes.fromhex(raw)
            self.pro.on_frame(aid, b)
            pgn = (aid >> 8) & 0x1FFFF
            if pgn == 127488 and len(b) >= 6:
                rpm = int.from_bytes(b[1:3], "little") * 0.25
                bst = round(int.from_bytes(b[3:5], "little") * 0.1 * 0.145038, 1)
                self._tl({"Engine RPM": f"{rpm:.0f}", "Boost Pressure": f"{bst} psi", "Trim/Tilt (%)": f"{b[5]}%"})
            elif pgn == 127489 and len(b) >= 12:
                oilp = round(int.from_bytes(b[1:3], "little") * 100 * 0.000145038, 1)
                clt = round((int.from_bytes(b[5:7], "little") * 0.01 - 273.15) * 1.8 + 32, 1)
                alt = round(int.from_bytes(b[7:9], "little") * 0.01, 2)
                self._tl({"Oil Pressure": f"{oilp} psi", "Coolant Temp": f"{clt} F", "Battery Voltage": f"{alt} V"})
            elif pgn == 129026 and len(b) >= 6:
                kts = round(int.from_bytes(b[4:6], "little") * 0.01 * 1.94384, 1)
                self._tl({"Sea Speed (kts)": f"{kts} kts"})
            elif pgn == 128267 and len(b) >= 5:
                self._tl({"Water Depth (ft)": f"{round(int.from_bytes(b[1:5], 'little') * 0.01 * 3.28084, 1)} ft"})
            elif pgn == 127245 and len(b) >= 6:
                self._tl({"Rudder Angle": f"{round(int.from_bytes(b[4:6], 'little', signed=True) * 0.0001 * 57.2958, 1)} deg"})
            elif pgn == 127505 and len(b) >= 4:
                self._tl({"Fuel Level (%)": f"{round(int.from_bytes(b[1:3], 'little') * 0.004, 1)}%"})
        except Exception: pass

    def _rec_tog(self, on):
        if on:
            os.makedirs("logs", exist_ok=True)
            fn = time.strftime("logs/seatrial_%Y%m%d_%H%M%S.csv")
            self._csv_f = open(fn, "w", newline=""); self._csv_w = csv.writer(self._csv_f)
            self._csv_w.writerow(["Timestamp", "Telemetry", "Active_Faults"])
            self.brec.setText("⏹ Stop CSV"); self.brec.setObjectName("r"); self.brec.setStyleSheet("background:#DA3633")
            self.statusBar().showMessage(f"Logging sea-trial CSV -> {fn}")
        else:
            if self._csv_f: self._csv_f.close(); self._csv_f = None
            self.brec.setText("⏺ Record CSV"); self.brec.setObjectName(""); self.brec.setStyleSheet("")
            self.statusBar().showMessage("Sea-trial CSV log saved.")

    def _tl(self, d):
        self._live.update(d)
        for k, v in d.items():
            if k in self.cards: self.cards[k].setText(f"{k}: {v}")
        if getattr(self, "_csv_f", None):
            self._csv_w.writerow([time.strftime("%H:%M:%S"), json.dumps(self._live), len(self.faults)])

    def _flt(self, spn, fmi, oc):
        nm, fd, nt = self.db.lookup(spn, fmi); tag = f"SPN {spn} FMI {fmi} (x{oc}): {nm}"
        if tag not in self.faults:
            self.faults.append(tag); self.dtbl.insertRow(0)
            for c, v in enumerate((f"ACTIVE SPN {spn}/{fmi}", "J1939 DM1", fd, nt)): self.dtbl.setItem(0, c, QTableWidgetItem(v))

    def _show_detail(self):
        r = self.dtbl.currentRow()
        if r < 0: return
        vals = [self.dtbl.item(r, c).text() if self.dtbl.item(r, c) else "" for c in range(4)]
        cd, oem, desc, notes = vals
        DIAGS = {
            "PINOUT-OBD2": "  _______________________________\n / 1  2  3  4  5  6  7  8        \\\n|  9 10 11 12 13 14 15 16        |\n \\_______________________________/\n [4:Chassis GND] [5:Sig GND] [6:CAN-H] [7:K-Line] [14:CAN-L] [16:+12V]",
            "PINOUT-ALDL12": "  _______________________\n | F  E  D  C  B  A      | <-- Latch Side (Top)\n | G  H  J  K  L  M      | <-- Bottom Row\n  \\_____________________/\n [A:GND->OBD 4/5] [B:Flash Jump] [E:160b] [M:8192b->OBD 7] [+12V->OBD 16]",
            "PINOUT-J1939-9": "      .---( A:GND )---.\n    ( G:J1708-     B:+12/24V )\n   (  F:J1708+  E:SHD  C:CAN-H  )\n    (       D:CAN-L           )\n      '-----------------------'\n [60 Ohms across C & D | 250k/500k J1939]",
            "PINOUT-NMEA2000": "      .---( 2:RED +12V )---.\n    ( 3:BLK GND     1:SHIELD )\n    ( 4:WHT CAN-H   5:BLU CAN-L )\n      '---------KEYWAY---------'\n [Micro-C 5-Pin | 250 kbps | 60 Ohms WHT-BLU]",
            "PINOUT-VOLVO-PENTA": " [Volvo 8-Pin EVC] 1:GND | 2:+12V | 5:CAN-H | 6:CAN-L (250k)\n [MerCruiser 10-Pin] A:GND | B:+12V | C:CAN-H | D:CAN-L (250k)"
        }
        diag = DIAGS.get(cd.strip(), "")
        txt = f"[{cd}] ({oem}) — {desc}\n\n{notes}" + (f"\n\n--- CONNECTOR PINOUT DIAGRAM ---\n{diag}" if diag else "")
        self.ddetail.setPlainText(txt)

    def _srch(self):
        self.dtbl.setRowCount(0); self.dtbl.resizeRowsToContents()
        for row in self.db.search(self.qin.text()):
            idx = self.dtbl.rowCount(); self.dtbl.insertRow(idx)
            for c, v in enumerate(row): self.dtbl.setItem(idx, c, QTableWidgetItem(str(v)))
    def _ldbc(self):
        p, _ = QFileDialog.getOpenFileName(self, "DBC", "", "DBC (*.dbc)")
        if p: self.w.dbc = cantools.database.load_file(p); QMessageBox.information(self, "DBC", f"Loaded {len(self.w.dbc.messages)} msgs")

    def _lcsv(self):
        p, _ = QFileDialog.getOpenFileName(self, "CSV", "", "CSV (*.csv)")
        if p: n = self.db.import_csv(p); self._srch(); QMessageBox.information(self, "CSV", f"Imported {n} codes")

    def _tx(self):
        try:
            aid, dat = int(self.tid.text().strip(), 16), bytes.fromhex(self.tdt.text().strip())
            if self.w.send(aid, dat, self.tex.isChecked(), self.fd.isChecked()): self.tlog.append(f"TX -> 0x{aid:X} [{dat.hex(chr(32)).upper()}]")
        except Exception as e: self.tlog.append(f"ERR -> {e}")


    def _on_ai(self, r):
        self.aout.append(r); marvin_say(r[:220])
    def _on_mic(self, s):
        if not s:
            self.aout.append('[MIC]: No speech detected'); return
        low = s.lower()
        if any(phrase in low for phrase in ('status report', 'bus status', 'j1939', 'active faults', 'no live telemetry')):
            self.aout.append(f'[MIC IGNORED SELF-ECHO]: {s}'); return
        self.aout.append(f'[HEARD]: {s}'); self.ain.setText(s); self._ask()

    def _sb(self, on):
        self.bmic.setEnabled(not on)
        if on: self.aout.append("[STANDING BY - waiting silently...]"); marvin_say("Standing by.")
        else: self.aout.append("[READY]")

    def _mic(self):
        self.aout.append("[LISTENING 8s...]"); threading.Thread(target=lambda: self.mic_res.emit(marvin_listen(8)), daemon=True).start()

    def _speak_live(self):
        stats = ", ".join(f"{k} {v}" for k, v in list(self._live.items())[:6]) or "no live telemetry yet"
        msg = f"Status report: {len(self.faults)} active faults. Live readings: {stats}."
        self.aout.append(f"[VOICE READOUT]: {msg}"); marvin_say(msg)

    def _ask(self):
        q = self.ain.text().strip() or "Analyze live bus."
        self.aout.append(f">>> {q}")
        threading.Thread(target=lambda: self.ai_res.emit(str(ask_ai(self.kin.text().strip(), q, self.w.logs, self.faults))), daemon=True).start()


    def _id_part(self, img_path):
        note = self.ain.text().strip()
        self.tabs.setCurrentIndex(3)
        self.aout.append(f"\n>>> [VISION PART & PINOUT SCAN]: {img_path}")
        threading.Thread(
            target=lambda: self.ai_res.emit(analyze_part_image(self.kin.text().strip(), img_path, note)),
            daemon=True
        ).start()


    def _rebuild_db(self):
        import subprocess, sys
        self.ddetail.setPlainText("Syncing GitHub repo & rebuilding Encyclopedia Galactica (diag.db)... Please wait...")
        def _run():
            repo_dir = os.path.dirname(DB)
            g = subprocess.run(["git", "-C", repo_dir, "pull", "--ff-only"], capture_output=True, text=True)
            git_msg = (g.stdout.strip() or g.stderr.strip() or "Offline / local mode")
            script = os.path.join(repo_dir, "seed_all_encyclopedia.py")
            res = subprocess.run([sys.executable, script], capture_output=True, text=True)
            db_msg = (res.stdout + "\n" + res.stderr).strip() or "Database rebuild finished."
            out = f"[GIT SYNC]: {git_msg}\n\n[DB REBUILD]:\n{db_msg}"
            QTimer.singleShot(0, lambda: (self.ddetail.setPlainText(out), self._srch()))
        threading.Thread(target=_run, daemon=True).start()


    def _load_to_tx(self):
        import re
        body = self.ddetail.toPlainText()
        m_tx = re.search(r"TX\s+(?:0x)?([0-9A-Fa-f]{3,8})", body)
        m_hx = re.search(r"HEX PAYLOAD:\s*([0-9A-Fa-f\s]+?)(?:\s*\(|\n|$)", body)
        if not (m_tx and m_hx):
            self.ddetail.append("\n[!] Select a UDS routine row first (must contain TX ID and HEX PAYLOAD).")
            return
        tx = m_tx.group(1).upper()
        hx = " ".join(m_hx.group(1).strip().upper().split())
        self.tid.setText(tx)
        self.tdt.setText(hx)
        self.tex.setChecked(len(tx) > 3)
        self.tabs.setCurrentIndex(2)
        self.tlog.append(f"[Loaded from DB] TX={tx} (29-bit={len(tx)>3}) DATA={hx}")

    def _chk_upd(self, silent=False):
        self._upd_silent = silent
        if not silent:
            self.bupd.setText("⏳ Checking...")
        from updater_feedback import check_for_update
        check_for_update(lambda avail, ver, err: self.upd_res.emit(avail, ver, err or ""))

    def _on_upd(self, avail, ver, err):
        from updater_feedback import get_local_version, apply_git_update
        cur = get_local_version()
        if err and not self._upd_silent:
            self.bupd.setText(f"🔄 v{cur}")
            QMessageBox.warning(self, "Update Check", f"Could not reach GitHub:\n{err}")
            return
        if avail:
            self.bupd.setText(f"⬆️ Update v{ver}")
            self.bupd.setStyleSheet("background:#D29922;color:#000;font-weight:bold")
            if not self._upd_silent and QMessageBox.question(self, "Update Available", f"Version {ver} is available (current: {cur}). Pull update now?") == QMessageBox.Yes:
                ok, out = apply_git_update()
                QMessageBox.information(self, "Update Result", f"Success: {ok}\n\n{out}\n\nRestart DieselGodSuite to apply code changes.")
        else:
            self.bupd.setText(f"✅ v{cur}")
            if not self._upd_silent:
                QMessageBox.information(self, "Up to Date", f"DieselGodSuite v{cur} is up to date.")

    def _open_fb(self):
        dlg = QDialog(self); dlg.setWindowTitle("Send Feedback / Bug Report"); dlg.resize(460, 320)
        lay = QVBoxLayout(dlg); kind = QComboBox(); kind.addItems(["Bug Report", "Feature Suggestion", "Pinout / DBC Request"])
        msg = QTextEdit(); msg.setPlaceholderText("Describe the bug, vehicle/ECU, or feature idea...")
        chk = QCheckBox("Attach recent AI & Bidirectional log tail"); chk.setChecked(True)
        btn = QPushButton("📨 Send to Developer"); lay.addWidget(QLabel("Category:")); lay.addWidget(kind); lay.addWidget(msg); lay.addWidget(chk); lay.addWidget(btn)
        def _send():
            txt = msg.toPlainText().strip()
            if not txt: return
            logs = (self.aout.toPlainText()[-1200:] + "\n" + self.tlog.toPlainText()[-1200:]) if chk.isChecked() else ""
            from updater_feedback import send_telemetry_or_feedback
            send_telemetry_or_feedback(kind.currentText(), txt, logs)
            QMessageBox.information(dlg, "Sent", "Feedback logged! (If offline, it will auto-send when back online.)")
            dlg.accept()
        btn.clicked.connect(_send); dlg.exec()

if __name__ == "__main__":
    app = QApplication(sys.argv); app.setStyleSheet(CSS); w = MainWindow(); w.show(); sys.exit(app.exec())
