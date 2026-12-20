import sqlite3, os
DB = os.path.expanduser("~/DieselGodSuite/diag.db")
NEW_ENTRIES = [
    ("PGN-127245", "NMEA2000", "PGN 127245 - Rudder Angle & Order", "100ms broadcast. Fields: Instance, Direction, Angle Order, Position (rad, +Stbd / -Port)."),
    ("PGN-127508", "NMEA2000", "PGN 127508 - Battery Status (House/Start)", "1500ms broadcast. Fields: Instance (0=Start, 1=House), Voltage (0.01V), Current (0.1A)."),
    ("PGN-128267", "NMEA2000", "PGN 128267 - Water Depth Below Transducer", "1000ms broadcast. Fields: SID, Depth (0.01m), Offset (m, +waterline / -keel)."),
    ("PGN-130306", "NMEA2000", "PGN 130306 - Wind Data (Apparent/True)", "100ms broadcast. Fields: Wind Speed (0.01 m/s), Wind Angle (0.0001 rad), Reference."),
    ("NMEA0183-DBT-GGA", "NMEA0183", "NMEA 0183 Sentences ($SDDBT, $GPGGA, $GPVTG)", "4800/38400 baud ASCII. $SDDBT=Depth | $GPGGA=GPS Fix | $GPVTG=COG/SOG knots."),
    ("CUMMINS-FC-559", "CUMMINS", "Cummins 559 / SPN 157 FMI 18 - Rail Pressure Low", "Check lift pump, suction restriction (<6 inHg), PRV leak-off, FCA (2-3 ohms), injector return."),
    ("CUMMINS-FC-1922", "CUMMINS", "Cummins 1922 / SPN 3251 FMI 0 - DPF Delta-P High", "Inspect delta-P sensor tubes for soot/water, check DOC face plugging & doser spray."),
    ("DETROIT-DDEC-SPN111", "DETROIT", "Detroit DD13/15 SPN 111 FMI 1 - Coolant Level Low", "Check surge tank level, inspect 3-pin level probe for corrosion, check water pump weep."),
    ("CAT-C7-C9-164-11", "CATERPILLAR", "Cat C7/C9/3126 HEUI 164-11 - ICP System Fault", "Check oil level/viscosity (aerated oil kills HEUI), IPR valve O-rings/screen, HPOP."),
    ("VOLVO-EVC-MID164", "VOLVO PENTA", "Volvo Penta EVC Bus Loss (MID 164 / MID 128)", "Verify 60 ohms across CAN-H/L, inspect 8-pin/6-pin Deutsch connectors for saltwater.")
]
OBD1_ENTRIES = [
    ("GM-12", "GM OBD-I / ALDL", "Code 12 - No Distributor Reference Pulse", "Normal diagnostic entry confirmation with Key On Engine Off."),
    ("GM-15", "GM OBD-I / ALDL", "Code 15 - Coolant Temp (ECT) Signal Low", "Check 2-pin ECT sensor (~3400 ohms at 70F, ~185 ohms at 210F)."),
    ("GM-21", "GM OBD-I / ALDL", "Code 21 - TPS Signal Voltage High", "Check TPS ground and verify idle voltage is 0.45V-0.65V (critical for 4L80E)."),
    ("GM-22", "GM OBD-I / ALDL", "Code 22 - TPS Signal Voltage Low", "Check 5V gray reference wire and adjust pump-mounted TPS on 6.2L/6.5L."),
    ("GM-24", "GM OBD-I / ALDL", "Code 24 - Vehicle Speed Sensor (VSS) Fault", "Check transfer case/tailshaft VSS buffer output (4000 ppm) and reluctor."),
    ("GM-33", "GM OBD-I / ALDL", "Code 33 - MAP Sensor Voltage High", "Check vacuum hose to MAP sensor for cracks and verify 5V reference."),
    ("GM-42", "GM OBD-I / ALDL", "Code 42 - Electronic Spark Timing (EST)", "Check ignition module bypass/EST wires (tan/black & white)."),
    ("FORD-11-111", "Ford EEC-IV", "Code 11 / 111 - System Pass", "All KOEO/KOER self-tests passed with zero stored faults."),
    ("FORD-23-121", "Ford EEC-IV", "Code 23 / 121 - TPS Out of Range", "Verify closed-throttle TPS voltage is 0.60V-1.00V."),
    ("CHRYSLER-12", "Chrysler SCI", "Code 12 - Battery Disconnected Recently", "Normal if battery was disconnected within last 50 key cycles."),
    ("CHRYSLER-55", "Chrysler SCI", "Code 55 - End of Fault Sequence", "All stored PCM flash codes have been displayed.")
]
def run():
    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS obd1_codes (code TEXT, system TEXT, title TEXT, description TEXT)")
    for code, mfg, title, desc in NEW_ENTRIES:
        c.execute("INSERT OR REPLACE INTO fault_codes (code, manufacturer, description, probable_causes, service_action) VALUES (?,?,?,?,?)", (code, mfg, title, desc, ""))
    for code, sys_name, title, desc in OBD1_ENTRIES:
        c.execute("DELETE FROM obd1_codes WHERE code=?", (code,))
        c.execute("INSERT INTO obd1_codes VALUES (?,?,?,?)", (code, sys_name, title, desc))
        c.execute("INSERT OR REPLACE INTO fault_codes (code, manufacturer, description, probable_causes, service_action) VALUES (?,?,?,?,?)", (code, sys_name, title, desc, ""))
    try: c.execute("INSERT INTO fault_fts(fault_fts) VALUES('rebuild')")
    except Exception: pass
    conn.commit(); conn.close()
    print(f"[+] Packed {len(NEW_ENTRIES)} Marine/Diesel + {len(OBD1_ENTRIES)} OBD-I codes into diag.db!")

if __name__ == "__main__": run()

# Auto-include OEM Component, Medium-Duty Cab-Over, and Class 8 / Trailer ABS Pinouts
try:
    import seed_component_pinouts, seed_med_duty_trucks, seed_class8_trailer
    seed_component_pinouts.seed()
    seed_med_duty_trucks.run()
    seed_med_duty_trucks.seed_pinouts()
    seed_class8_trailer.seed()
except Exception as _e:
    print("Note running extended pinout seeders:", _e)

try:
    import seed_uds_heavy_med
    seed_uds_heavy_med.seed()
except Exception as _e:
    print("Note running UDS heavy/med seeder:", _e)
