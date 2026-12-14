import struct
import cantools

class ProtocolDecoder:
    def __init__(self):
        self.dbc = None
        self.dbc_name = "None"
        self.pgn_map = {
            61444: ("EEC1 (Engine Controller 1)", self._dec_eec1),
            65262: ("ET1 (Engine Temp 1)", self._dec_et1),
            65263: ("EFL/P1 (Fluid Level/Pressure)", self._dec_eflp1),
            65265: ("CCVS (Cruise/Vehicle Speed)", self._dec_ccvs),
            65266: ("LFE (Fuel Economy)", self._dec_lfe),
            65270: ("IC1 (Intake/Exhaust Cond)", self._dec_ic1),
            65271: ("VEP1 (Vehicle Elec Power)", self._dec_vep1),
            65226: ("DM1 (Active Diagnostic DTCs)", self._dec_dm1),
            65227: ("DM2 (Prev Active DTCs)", self._dec_dm1),
        }

    def load_dbc(self, path):
        self.dbc = cantools.database.load_file(path)
        self.dbc_name = path.split("/")[-1]
        return len(self.dbc.messages)

    @staticmethod
    def extract_j1939_pgn(can_id):
        pf = (can_id >> 16) & 0xFF
        ps = (can_id >> 8) & 0xFF
        sa = can_id & 0xFF
        dp = (can_id >> 24) & 0x01
        pgn = (dp << 16) | (pf << 8) if pf < 240 else (dp << 16) | (pf << 8) | ps
        return pgn, sa

    def decode_frame(self, arb_id, data_bytes, is_ext=False):
        if not isinstance(data_bytes, (bytes, bytearray, list)):
            return None
        raw = bytes(data_bytes)

        # 1. Try loaded DBC first
        if self.dbc:
            try:
                msg = self.dbc.get_message_by_frame_id(arb_id)
                decoded = msg.decode(raw, decode_choices=True)
                sig_str = " | ".join(f"{k}: {v:.2f}" if isinstance(v, float) else f"{k}: {v}" for k, v in decoded.items())
                return {"proto": "DBC", "name": msg.name, "summary": sig_str, "signals": decoded}
            except Exception:
                pass

        # 2. Try SAE J1939 29-bit PGN decoding
        if is_ext and len(raw) >= 8:
            pgn, sa = self.extract_j1939_pgn(arb_id)
            if pgn in self.pgn_map:
                name, fn = self.pgn_map[pgn]
                summary, signals = fn(raw)
                return {"proto": f"J1939 SA:0x{sa:02X}", "name": f"PGN {pgn} {name}", "summary": summary, "signals": signals}
            return {"proto": f"J1939 SA:0x{sa:02X}", "name": f"PGN {pgn} (0x{pgn:04X})", "summary": raw.hex(" ").upper(), "signals": {}}

        return None

    def _dec_eec1(self, d):
        torque = d[2] - 125 if d[2] != 0xFF else None
        rpm = struct.unpack_from("<H", d, 3)[0] * 0.125 if struct.unpack_from("<H", d, 3)[0] != 0xFFFF else None
        sigs = {}
        parts = []
        if rpm is not None:
            sigs["Engine_RPM"] = round(rpm, 1)
            parts.append(f"RPM: {rpm:.1f}")
        if torque is not None:
            sigs["Driver_Torque_Pct"] = torque
            parts.append(f"Torque: {torque}%")
        return " | ".join(parts) or d.hex(" ").upper(), sigs

    def _dec_et1(self, d):
        coolant = d[0] - 40 if d[0] != 0xFF else None
        fuel_t = d[1] - 40 if d[1] != 0xFF else None
        oil_t = struct.unpack_from("<H", d, 2)[0] * 0.03125 - 273 if struct.unpack_from("<H", d, 2)[0] != 0xFFFF else None
        sigs, parts = {}, []
        if coolant is not None:
            sigs["Coolant_C"] = coolant
            parts.append(f"Coolant: {coolant}°C")
        if oil_t is not None:
            sigs["Oil_Temp_C"] = round(oil_t, 1)
            parts.append(f"OilTemp: {oil_t:.1f}°C")
        if fuel_t is not None:
            sigs["Fuel_Temp_C"] = fuel_t
            parts.append(f"FuelTemp: {fuel_t}°C")
        return " | ".join(parts) or d.hex(" ").upper(), sigs

    def _dec_eflp1(self, d):
        fuel_p = d[0] * 4 if d[0] != 0xFF else None
        oil_p = d[3] * 4 if d[3] != 0xFF else None
        sigs, parts = {}, []
        if oil_p is not None:
            sigs["Oil_Press_kPa"] = oil_p
            parts.append(f"OilPress: {oil_p} kPa ({oil_p*0.145:.1f} psi)")
        if fuel_p is not None:
            sigs["Fuel_Press_kPa"] = fuel_p
            parts.append(f"FuelPress: {fuel_p} kPa")
        return " | ".join(parts) or d.hex(" ").upper(), sigs

    def _dec_ccvs(self, d):
        spd = struct.unpack_from("<H", d, 1)[0] / 256.0 if struct.unpack_from("<H", d, 1)[0] != 0xFFFF else None
        sigs, parts = {}, []
        if spd is not None:
            sigs["Wheel_Speed_kmh"] = round(spd, 1)
            parts.append(f"Speed: {spd:.1f} km/h ({spd*0.621371:.1f} mph)")
        return " | ".join(parts) or d.hex(" ").upper(), sigs

    def _dec_lfe(self, d):
        rate = struct.unpack_from("<H", d, 0)[0] * 0.05 if struct.unpack_from("<H", d, 0)[0] != 0xFFFF else None
        sigs, parts = {}, []
        if rate is not None:
            sigs["Fuel_Rate_Lh"] = round(rate, 2)
            parts.append(f"FuelRate: {rate:.2f} L/h")
        return " | ".join(parts) or d.hex(" ").upper(), sigs

    def _dec_ic1(self, d):
        boost = d[1] * 2 if d[1] != 0xFF else None
        intake_t = d[2] - 40 if d[2] != 0xFF else None
        sigs, parts = {}, []
        if boost is not None:
            sigs["Boost_kPa"] = boost
            parts.append(f"Boost: {boost} kPa ({boost*0.145:.1f} psi)")
        if intake_t is not None:
            sigs["Intake_Temp_C"] = intake_t
            parts.append(f"IAT: {intake_t}°C")
        return " | ".join(parts) or d.hex(" ").upper(), sigs

    def _dec_vep1(self, d):
        batt = struct.unpack_from("<H", d, 4)[0] * 0.05 if struct.unpack_from("<H", d, 4)[0] != 0xFFFF else None
        sigs, parts = {}, []
        if batt is not None:
            sigs["Battery_V"] = round(batt, 2)
            parts.append(f"Batt: {batt:.2f} V")
        return " | ".join(parts) or d.hex(" ").upper(), sigs

    def _dec_dm1(self, d):
        lamps = d[0]
        spn = d[2] | (d[3] << 8) | ((d[4] & 0xE0) << 11)
        fmi = d[4] & 0x1F
        oc = d[5] & 0x7F
        return f"Lamps=0x{lamps:02X} | SPN {spn} FMI {fmi} (Count: {oc})", {"DM1_SPN": spn, "DM1_FMI": fmi}
