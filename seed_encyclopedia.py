import sqlite3, os

DB_PATH = os.path.expanduser("~/DieselGodSuite/diag.db")

ENTRIES = [
    ("PINOUT-OBD2", "16-Pin OBD-II (J1962) Connector Pinout",
     "Pin 2: J1850 VPW/PWM (+) | Pin 4: Chassis GND | Pin 5: Signal GND | Pin 6: CAN High (60 ohm w/ Pin 14 key off) | Pin 7: ISO 9141/KWP2000 K-Line | Pin 10: J1850 PWM (-) | Pin 14: CAN Low | Pin 15: L-Line | Pin 16: +12V Battery Unswitched."),
    ("PINOUT-ALDL12", "GM 12-Pin OBD-I (ALDL) Connector & VAG-KKL Wiring",
     "Top (Latch): F-E-D-C-B-A | Bottom: G-H-J-K-L-M. Pin A: Ground (to OBD2 4+5) | Pin B: Diagnostic Enable (jumper A+B to flash codes) | Pin E: 160-baud UART | Pin M: 8192-baud bidirectional data (1990s ECM & 4L80E TCM -> connect to OBD2 Pin 7 K-Line). Pull +12V to OBD2 Pin 16."),
    ("PINOUT-J1939-9", "Heavy-Duty 9-Pin Deutsch (SAE J1939 Type 1/2) Pinout",
     "Pin A: Battery GND (-) | Pin B: +12V/+24V Unswitched Power | Pin C: J1939 CAN High (+) | Pin D: J1939 CAN Low (-) | Pin E: CAN Shield | Pin F: J1708/J1587 (+) | Pin G: J1708/J1587 (-). Backbone termination: 60 ohms across C & D."),
    ("PINOUT-NMEA2000", "Marine NMEA 2000 Micro-C 5-Pin Connector Pinout",
     "Pin 1 (Bare): Shield | Pin 2 (Red): NET-S (+12V Power) | Pin 3 (Black): NET-C (Ground) | Pin 4 (White): NET-H (CAN High) | Pin 5 (Blue): NET-L (CAN Low). Backbone runs 250 kbps CAN; 60 ohms between White & Blue."),
    ("PINOUT-VOLVO-PENTA", "Volvo Penta / MerCruiser Marine Diagnostic Plugs",
     "Volvo Penta 8-Pin EVC/EDC: Pin 1 GND, Pin 2 +12V, Pin 5/6 CAN H/L (J1939 250k). MerCruiser 10-Pin DLC (SmartCraft): Pin A GND, Pin B +12V, Pin C/D CAN H/L (250k)."),
    ("PGN-127488", "NMEA 2000 PGN 127488 - Engine Parameters, Rapid Update",
     "Broadcasts every 100ms at 250 kbps. Fields: Engine Instance (0=Port/Single, 1=Stbd), Engine Speed (RPM, 0.25 rpm/bit), Boost Pressure (Pa), Trim/Tilt (%)."),
    ("PGN-127489", "NMEA 2000 PGN 127489 - Engine Parameters, Dynamic",
     "Broadcasts every 500ms. Fields: Oil Pressure (Pa), Oil Temp (K), Coolant Temp (K), Alternator Voltage (V), Fuel Rate (L/h), Total Engine Hours (s), Coolant Pressure, Discrete Warning Status Flags."),
    ("PGN-127505", "NMEA 2000 PGN 127505 - Fluid Level (Fuel/Water/Holding)",
     "Fields: Fluid Instance, Fluid Type (0=Fuel, 1=Fresh Water, 2=Waste Water, 3=Live Well, 4=Oil), Level (%), Tank Capacity (Liters)."),
    ("PGN-129025", "NMEA 2000 PGN 129025 - Position, Rapid Update (GPS)",
     "Broadcasts every 100ms. Fields: Latitude and Longitude (1e-7 degrees). Essential for sea-trial speed/course correlation."),
    ("BUS-CHECK-CAN", "CAN Bus Physical Layer Quick Diagnostics (60-Ohm Rule)",
     "Key OFF, battery disconnected: Measure resistance between CAN_H and CAN_L. 60 ohms = healthy dual 120-ohm terminators. 120 ohms = one terminator open/unplugged. 0 ohms = wires shorted together. Key ON idle voltage: CAN_H ~2.6-3.5V, CAN_L ~1.5-2.4V (sum = ~5.0V)."),
    ("BUS-CHECK-J1708", "SAE J1708 / J1587 Legacy Heavy-Duty Bus Diagnostics",
     "9600 bps RS-485 differential bus (Deutsch Pins F & G). Key ON idle voltage: Pin F (+) sits ~3.5-4.5V, Pin G (-) sits ~0.5-1.5V. Do NOT connect standard CAN transceivers directly to J1708."),
    ("GM-62-65-CHECK", "GM 6.2L / 6.5L Mechanical & DS4 Diesel Field Checks",
     "6.2L Mechanical: Check fuel shutoff solenoid (+12V at injection pump), glow plug controller relay, and 4L80E standalone TCM TPS/VSS/RPM inputs (ALDL Pin M 8192 baud). 6.5L DS4: Check PMD (Pump Mounted Driver) heat-sink relocation and optical sensor harness.")
]
def seed():
    if not os.path.exists(DB_PATH):
        print(f"[!] Database not found at {DB_PATH}"); return
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%';")
    tables = [r[0] for r in cur.fetchall()]
    target = next((t for t in tables if any(k in t for k in ("diag","code","fts","kb"))), tables[0] if tables else None)
    if not target:
        cur.execute("CREATE VIRTUAL TABLE diag_fts USING fts5(code, title, description);")
        target = "diag_fts"
    cur.execute(f"PRAGMA table_info({target});")
    cols = [r[1] for r in cur.fetchall()]
    inserted = 0
    for code, title, desc in ENTRIES:
        cur.execute(f"SELECT 1 FROM {target} WHERE {cols[0]} = ?", (code,))
        if cur.fetchone(): continue
        vals = ([code, title, desc] + [""] * (len(cols) - 3)) if len(cols) >= 3 else [f"{code}: {title}", desc]
        cur.execute(f"INSERT INTO {target} VALUES ({','.join(['?']*len(cols))})", vals)
        inserted += 1
    conn.commit(); conn.close()
    print(f"[+] Added {inserted} entries to '{target}' in {DB_PATH}.")

if __name__ == "__main__":
    seed()
