import os, csv, socket, struct, subprocess, threading, time, sqlite3
import can, serial, cantools
from PySide6.QtCore import QObject, Signal

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diag.db")

SPNS = [
    (190, "Engine Speed", "RPM", "Crankshaft speed / ECM tach"),
    (110, "Engine Coolant Temp", "C", "Jacket water coolant temp"),
    (100, "Engine Oil Pressure", "kPa", "Main oil gallery pressure"),
    (94, "Fuel Delivery Pressure", "kPa", "Lift pump supply pressure"),
    (157, "Injector Metering Rail 1", "MPa", "High-pressure common rail"),
    (102, "Intake Manifold Pressure", "kPa", "Turbo boost pressure"),
    (168, "Battery Potential", "V", "Switched ECM battery voltage"),
    (3226, "Aftertreatment Outlet NOx", "ppm", "SCR outlet NOx sensor"),
    (3251, "DPF Differential Pressure", "kPa", "Soot delta-P across DPF"),
    (1761, "DEF Tank Level", "%", "Diesel Exhaust Fluid tank level"),
]

FMIS = [
    (0, "Above Normal - Most Severe"), (1, "Below Normal - Most Severe"),
    (2, "Data Erratic / Intermittent"), (3, "Voltage Above Normal / High"),
    (4, "Voltage Below Normal / Low"), (5, "Current Below Normal / Open"),
    (6, "Current Above Normal / Ground"), (7, "Mechanical Not Responding"),
    (9, "Abnormal Update Rate / Timeout"), (12, "Bad Intelligent Device"),
    (31, "Condition Exists"),
]

DTCS = [
    ("P0087", "Generic", "Fuel Rail Pressure Low", "Check lift pump, relief valve, SCV."),
    ("P0088", "Generic", "Fuel Rail Pressure High", "Check rail sensor bias, regulator."),
    ("P0299", "Generic", "Turbo Underboost", "Check VGT linkage, CAC boots, MAP."),
    ("P20EE", "Generic", "SCR NOx Efficiency Low", "Test DEF dosing and NOx sensors."),
    ("P2463", "Generic", "DPF Soot Restriction", "Verify delta-P tubes before regen."),
    ("U0100", "Generic", "Lost Comm With ECM", "Verify 60 ohms across CAN-H/L."),
]

class DiagnosticDB:
    def __init__(self):
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("CREATE TABLE IF NOT EXISTS spns (spn INTEGER PRIMARY KEY, name TEXT, unit TEXT, notes TEXT)")
            c.execute("CREATE TABLE IF NOT EXISTS fmis (fmi INTEGER PRIMARY KEY, descr TEXT)")
            c.execute("CREATE TABLE IF NOT EXISTS dtcs (code TEXT PRIMARY KEY, oem TEXT, descr TEXT, notes TEXT)")
            c.executemany("INSERT OR IGNORE INTO spns VALUES (?,?,?,?)", SPNS)
            c.executemany("INSERT OR IGNORE INTO fmis VALUES (?,?)", FMIS)
            c.executemany("INSERT OR IGNORE INTO dtcs VALUES (?,?,?,?)", DTCS)
            conn.commit()

    def lookup_spn(self, spn, fmi):
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            sr = c.execute("SELECT name, notes FROM spns WHERE spn=?", (spn,)).fetchone()
            fr = c.execute("SELECT descr FROM fmis WHERE fmi=?", (fmi,)).fetchone()
            return (sr[0] if sr else f"SPN {spn}", fr[0] if fr else f"FMI {fmi}", sr[1] if sr else "Import DBC/CSV or ask AI.")

    def search(self, q):
        like = f"%{q.strip()}%"
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            out = list(c.execute("SELECT code, oem, descr, notes FROM dtcs WHERE code LIKE ? OR oem LIKE ? OR descr LIKE ? LIMIT 100", (like, like, like)))
            if q.strip().isdigit():
                for r in c.execute("SELECT spn, name, unit, notes FROM spns WHERE spn=?", (int(q.strip()),)):
                    out.append((f"SPN {r[0]}", "SAE J1939", f"{r[1]} ({r[2]})", r[3]))
            return out

    def import_csv(self, path):
        cnt = 0
        with open(path, newline="", encoding="utf-8-sig") as f, sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            for r in csv.DictReader(f):
                code = r.get("code", "").strip()
                if code:
                    c.execute("INSERT OR REPLACE INTO dtcs VALUES (?,?,?,?)", (code, r.get("oem", "OEM").strip(), r.get("description", "").strip(), r.get("service_notes", "").strip()))
                    cnt += 1
            conn.commit()
        return cnt

def decode_j1939(pgn, data):
    out = {}
    if len(data) < 8:
        return out
    if pgn == 61444:
        rpm = struct.unpack_from("<H", data, 3)[0]
        if rpm != 0xFFFF:
            out["Engine RPM"] = f"{rpm * 0.125:.1f} rpm"
        if data[2] != 0xFF:
            out["Actual Torque"] = f"{data[2] - 125} %"
    elif pgn == 65262 and data[0] != 0xFF:
        out["Coolant Temp"] = f"{data[0] - 40} C"
    elif pgn == 65263 and data[3] != 0xFF:
        out["Oil Pressure"] = f"{data[3] * 4} kPa"
    elif pgn == 65270 and data[1] != 0xFF:
        out["Boost Pressure"] = f"{data[1] * 2} kPa"
    elif pgn == 65271:
        v = struct.unpack_from("<H", data, 4)[0]
        if v != 0xFFFF:
            out["Battery Voltage"] = f"{v * 0.05:.2f} V"
    return out

class BusWorker(QObject):
    frame_rx = Signal(str, str, str, str)
    telem_rx = Signal(dict)
    fault_rx = Signal(int, int, int)
    status_rx = Signal(str)

    def __init__(self):
        super().__init__()
        self.running = False
        self.bus = self.elm = self.kline = self.dbc = None
        self.logs = []

    def bring_up_slcan(self, port="/dev/ttyACM0", bitrate=250000, iface="can0"):
        flag = {125000: "-s4", 250000: "-s5", 500000: "-s6", 1000000: "-s8"}.get(bitrate, "-s5")
        for cmd in [["sudo", "pkill", "-f", f"slcand.*{iface}"], ["sudo", "slcand", "-o", "-c", flag, port, iface], ["sudo", "ip", "link", "set", "up", iface]]:
            subprocess.run(cmd, check=False)

    def start_can(self, channel="can0", fd=False):
        self.stop()
        try:
            self.bus = can.interface.Bus(channel=channel, interface="socketcan", fd=fd)
            self.running = True
            self.status_rx.emit(f"Connected: SocketCAN ({channel}, FD={fd})")
            threading.Thread(target=self._can_loop, daemon=True).start()
        except Exception as e:
            self.status_rx.emit(f"SocketCAN Error: {e}")

    def start_elm(self, host="192.168.0.10", port=35000):
        self.stop()
        try:
            self.elm = socket.create_connection((host, port), timeout=5)
            self.running = True
            self.status_rx.emit(f"Connected: ELM327 ({host}:{port})")
            threading.Thread(target=self._elm_loop, daemon=True).start()
        except Exception as e:
            self.status_rx.emit(f"ELM327 Error: {e}")

    def start_kline(self, port="/dev/diag_kline", baud=10400):
        self.stop()
        try:
            self.kline = serial.Serial(port, baudrate=baud, timeout=0.5)
            self.running = True
            self.status_rx.emit(f"Connected: FTDI K-Line ({port})")
            threading.Thread(target=self._kline_loop, daemon=True).start()
        except Exception as e:
            self.status_rx.emit(f"K-Line Error: {e}")

    def stop(self):
        self.running = False
        for o in (self.bus, self.elm, self.kline):
            if o:
                try:
                    o.shutdown() if hasattr(o, "shutdown") else o.close()
                except Exception:
                    pass
        self.bus = self.elm = self.kline = None
        self.status_rx.emit("Disconnected")

    def send_frame(self, arb_id, data, ext=True, fd=False):
        if not self.bus:
            self.status_rx.emit("SocketCAN not active.")
            return False
        try:
            self.bus.send(can.Message(arbitration_id=arb_id, data=data, is_extended_id=ext, is_fd=fd))
            self.status_rx.emit(f"TX -> 0x{arb_id:X}")
            return True
        except Exception as e:
            self.status_rx.emit(f"TX Error: {e}")
            return False

    def _rec(self, line):
        self.logs.append(line)
        if len(self.logs) > 120:
            self.logs.pop(0)

    def _can_loop(self):
        while self.running and self.bus:
            msg = self.bus.recv(timeout=0.5)
            if not msg:
                continue
            ts = f"{msg.timestamp:.3f}"
            idh = f"0x{msg.arbitration_id:08X}" if msg.is_extended_id else f"0x{msg.arbitration_id:03X}"
            raw = msg.data.hex(" ").upper()
            info = "CAN-FD" if msg.is_fd else ("29-bit" if msg.is_extended_id else "11-bit")
            telem = {}
            if self.dbc:
                try:
                    for k, v in self.dbc.decode_message(msg.arbitration_id, msg.data).items():
                        telem[k] = str(v)
                    info += " [DBC]"
                except Exception:
                    pass
            if msg.is_extended_id:
                pgn = (msg.arbitration_id >> 8) & 0x3FFFF
                if ((pgn >> 8) & 0xFF) < 240:
                    pgn &= 0x3FF00
                sa = msg.arbitration_id & 0xFF
                info += f" PGN:{pgn} SA:0x{sa:02X}"
                telem.update(decode_j1939(pgn, bytes(msg.data)))
                if pgn == 65226 and len(msg.data) >= 6:
                    spn = msg.data[2] | (msg.data[3] << 8) | ((msg.data[4] & 0xE0) << 11)
                    if spn > 0:
                        self.fault_rx.emit(spn, msg.data[4] & 0x1F, msg.data[5] & 0x7F)
            if telem:
                self.telem_rx.emit(telem)
            self._rec(f"{ts} | {idh} | {info} | {raw}")
            self.frame_rx.emit(ts, idh, info, raw)

    def _elm_loop(self):
        cr = chr(13).encode()
        for cmd in [b"ATZ" + cr, b"ATE0" + cr, b"ATL0" + cr, b"ATH1" + cr, b"ATSP0" + cr, b"ATMA" + cr]:
            if not self.running:
                return
            self.elm.sendall(cmd)
            time.sleep(0.25)
        buf = ""
        while self.running and self.elm:
            try:
                chunk = self.elm.recv(512).decode(errors="ignore")
                if not chunk:
                    break
                buf += chunk
                while chr(13) in buf:
                    line, buf = buf.split(chr(13), 1)
                    line = line.strip()
                    if line and line != ">":
                        ts = f"{time.time():.3f}"
                        self._rec(f"{ts} | ELM | {line}")
                        self.frame_rx.emit(ts, "ELM327", "ASCII/CAN", line)
            except Exception:
                break

    def _kline_loop(self):
        while self.running and self.kline:
            data = self.kline.read(64)
            if data:
                ts = f"{time.time():.3f}"
                raw = data.hex(" ").upper()
                self._rec(f"{ts} | KLINE | {raw}")
                self.frame_rx.emit(ts, "K-LINE", "ISO9141/KWP", raw)

def is_online():
    try:
        socket.setdefaulttimeout(2.0)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect(("8.8.8.8", 53))
        return True
    except OSError:
        return False

def ask_gemini(api_key, question, logs, faults):
    if not is_online():
        return "[OFFLINE MODE] No internet detected. Use Faults & Offline DB or DBC files."
    if not api_key.strip():
        return "[API KEY REQUIRED] Paste your GEMINI_API_KEY above to enable online AI analysis."
    try:
        from google import genai
        client = genai.Client(api_key=api_key.strip())
        prompt = f"Master heavy-duty diesel, off-highway & marine diagnostic engineer. Be direct. FAULTS: {faults[-10:]} | BUS LOG: {logs[-30:]} | QUESTION: {question}"
        return client.models.generate_content(model="gemini-2.5-flash", contents=prompt).text
    except Exception as e:
        return f"[AI Error] {e}"
