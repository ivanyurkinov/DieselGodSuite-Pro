import os, sqlite3

DB_PATH = os.path.expanduser("~/DieselGodSuite/diag.db")

UDS_ENTRIES = [
    ("Cummins (ISX15 / X15 / CM2350)", "ECM (0x00)", "0x18DA00F9", "0x18DAF900", "0x31", "0x01 0xF0 0x01",
     "DPF Stationary Regeneration", "31 01 F0 01",
     "Prerequisites: Engine at operating temp (>160F), park brake SET, transmission in Neutral, PTO OFF, no active rail/EGT faults. Send 10 03 + keep 3E 00 Tester Present active."),
    ("Cummins (ISX15 / X15 / CM2350)", "ECM (0x00)", "0x18DA00F9", "0x18DAF900", "0x31", "0x01 0xF0 0x05",
     "VGT Actuator Calibration / Sweep", "31 01 F0 05",
     "Key ON, Engine OFF. Commands Holset VGT actuator through full open/close end-stops to verify travel and zero position."),
    ("Cummins (ISX15 / X15 / CM2350)", "ECM (0x00)", "0x18DA00F9", "0x18DAF900", "0x2F", "0xF1 0x10",
     "Cylinder Cutout Test (Cyl 1-6)", "2F F1 10 03 01",
     "Replace final byte (01-06) for target cylinder; send 2F F1 10 00 to return control to ECM. Monitor engine RPM drop and fuel rate delta."),
    ("Detroit Diesel (DD13 / DD15)", "MCM2.1 (0x00)", "0x18DA00F9", "0x18DAF900", "0x31", "0x01 0x03 0x02",
     "DPF Parked Regeneration", "31 01 03 02",
     "Requires CPC4 Park Brake interlock + Neutral + Coolant >140F. Send 10 03 Extended Session first."),
    ("Detroit Diesel (DD13 / DD15)", "ACM2.1 (0x3D)", "0x18DA3DF9", "0x18DAF93D", "0x31", "0x01 0x04 0x10",
     "DEF Dosing Quantity / Spray Test", "31 01 04 10",
     "Remove DEF doser from exhaust pipe into graduated cylinder before running; commands timed DEF spray pulse."),
    ("Paccar MX-13 / Volvo D13", "EMS (0x00)", "0x18DA00F9", "0x18DAF900", "0x31", "0x01 0xD0 0x01",
     "DPF Service Regen & Soot Reset", "31 01 D0 01",
     "500 kbps J1939 Green 9-Pin connector. Ensure exhaust area clear of flammables before commanding."),
    ("Isuzu (4HK1 / 6HK1)", "ECM (0x7E0)", "0x7E0", "0x7E8", "0x31", "0x01 0x02 0x01",
     "Isuzu DPF Forced Regeneration", "04 31 01 02 01 00 00 00",
     "500 kbps OBD-II (Pins 6/14). Warm engine, park brake ON, A/C OFF. Keep 02 3E 00 Tester Present running."),
    ("Hino (J05E / J08E)", "ECM (0x7E0)", "0x7E0", "0x7E8", "0x31", "0x01 0xF1 0x02",
     "Hino DPR Manual Forced Regen", "04 31 01 F1 02 00 00 00",
     "500 kbps OBD-II. Verify 5th exhaust fuel injector is clean and DPR differential pressure is within range."),
    ("Mitsubishi Fuso (4P10 / Duonic)", "TCM (0x7E1)", "0x7E1", "0x7E9", "0x31", "0x01 0x05 0x01",
     "Duonic Dual-Clutch Kiss-Point Relearn", "04 31 01 05 01 00 00 00",
     "Engine idling at normal operating temp, foot firmly on service brake, shift lever in P/N."),
    ("Aisin (450-43LE / A465 Med-Duty)", "TCM (0x7E1)", "0x7E1", "0x7E9", "0x31", "0x01 0x01 0x04",
     "Aisin Transmission Adaptive Shift Reset", "04 31 01 01 04 00 00 00",
     "Clears learned clutch fill pressures after fluid/solenoid service; perform gentle 1-6 upshift drive cycle afterward."),
]

def seed():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    names = [e[6] for e in UDS_ENTRIES]
    cur.execute(f"DELETE FROM uds_routines WHERE name IN ({','.join('?'*len(names))})", names)
    cur.executemany(
        "INSERT INTO uds_routines (manufacturer, ecu_name, tx_id, rx_id, service, did_or_rid, name, payload_hex, notes) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", UDS_ENTRIES
    )
    # Mirror into fault_codes so FTS5 search in Tab 2 also finds these UDS procedures offline
    codes = [f"UDS-{i+1:02d}" for i in range(len(UDS_ENTRIES))]
    cur.execute(f"DELETE FROM fault_codes WHERE code IN ({','.join('?'*len(codes))})", codes)
    mirror = [
        ("UDS", e[1], f"UDS-{i+1:02d}", e[0], f"{e[6]} (TX {e[2]} -> RX {e[3]})",
         f"HEX PAYLOAD: {e[7]} (Service {e[4]} | RID/DID {e[5]})", e[8])
        for i, e in enumerate(UDS_ENTRIES)
    ]
    cur.executemany(
        "INSERT INTO fault_codes (protocol, system, code, manufacturer, description, probable_causes, service_action) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)", mirror
    )
    cur.execute("INSERT INTO fault_fts(fault_fts) VALUES('rebuild')")
    conn.commit()
    conn.close()
    print(f"Packed {len(UDS_ENTRIES)} Class 8 & Medium-Duty UDS routines into diag.db!")

if __name__ == "__main__":
    seed()
