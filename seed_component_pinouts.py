import os, sqlite3

DB_PATH = os.path.expanduser("~/DieselGodSuite/diag.db")

ENTRIES = [
    ("PINOUT", "4L80E Transmission", "PINOUT-4L80E-20PIN", "GM",
     "4L80E 20-Pin Round Case Connector — Location, Wire Colors & Ohm Specs",
     "Passenger side of 4L80E case above pan rail. Solenoid failure, internal harness ATF wicking, or broken lock tab.",
     "PIN A: Lt Grn (Shift Solenoid A 1-2, 20-40 ohm) | PIN B: Yel/Blk (Shift Solenoid B 2-3, 20-40 ohm) | PIN C: Red/Blk (EPC Force Motor +, 3.5-8 ohm) | PIN D: Lt Blu/Wht (EPC -) | PIN E: Pink (+12V Ign Feed to A/B/TCC) | PIN L: Yel/Blk (TFT Sensor Signal) | PIN M: Blk (TFT Ground) | PIN N: Brn (TFP Switch A) | PIN P: Dk Blu (TFP Switch C) | PIN R: Wht (TFP Switch B) | PIN S: Tan/Blk (TCC PWM Solenoid, 10-15 ohm). Truth Table: 1st=A ON/B ON, 2nd=A OFF/B ON, 3rd=A OFF/B OFF, 4th=A ON/B OFF."),
    ("PINOUT", "4L80E Transmission", "PINOUT-4L80E-SPEED", "GM",
     "4L80E ISS & OSS Speed Sensors — Location & Resistance Specs",
     "Driver side of 4L80E case: ISS near front bellhousing, OSS near rear tailhousing. Metal debris on magnet or open coil.",
     "2-Pin Weather-Pack Connectors: Pin A = Yel/Blk (Signal +), Pin B = PPL/Wht (Low Ref). Coil Resistance: 900-1400 ohms at 70F. AC Output: >0.5V AC cranking / >2.0V AC spinning. ISS reads turbine shaft; OSS reads output shaft (40 pulses/rev)."),
    ("PINOUT", "4L60E Transmission", "PINOUT-4L60E-20PIN", "GM",
     "4L60E 20-Pin Case Pass-Through Connector — Pinout & Wire Colors",
     "Passenger side of 4L60E transmission case. Check Pink Pin E for +12V key-on power first if stuck in 3rd gear limp mode.",
     "PIN A: Lt Grn (1-2 Shift Sol) | PIN B: Yel/Blk (2-3 Shift Sol) | PIN C: Red/Blk (EPC +) | PIN D: Lt Blu/Wht (EPC -) | PIN E: Pink (+12V Ign) | PIN L: Yel/Blk (TFT Sig) | PIN M: Blk (TFT Gnd) | PIN N/R/P: Brn/Wht/Dk Blu (Manifold Pressure Switches A/B/C) | PIN S: Tan/Blk (TCC) | PIN U: Brn (3-2 Downshift Sol, 20-40 ohm)."),
]

ENTRIES += [
    ("PINOUT", "GM-62D-TPS", "PINOUT-62D-TPS", "GM / Stanadyne",
     "6.2L / 6.5L DB2 Injection Pump TPS (Throttle Position Sensor) Pinout",
     "LOCATION: Driver side of Stanadyne DB2 mechanical injection pump throttle shaft.\n"
     "PINOUT (3-Pin Weather-Pack):\n"
     "Pin A (Gray): +5V Reference from TCM | Pin B (Dark Blue): TPS Signal (0.5V-4.5V)\n"
     "Pin C (Black): Sensor Ground Return",
     "ADJUSTMENT: Loosen two Torx screws with key ON, engine OFF; rotate TPS until Pin B reads "
     "0.60V-0.70V at idle stop and sweeps smoothly to >3.8V at full throttle without dead spots."),

    ("PINOUT", "GM-65D-PMD", "PINOUT-65D-PMD", "GM / Stanadyne",
     "6.5L DS4 Pump-Mounted Driver (PMD / FSD) 6-Pin Harness Pinout",
     "LOCATION: Side of DS4 injection pump (or remote-mounted on heatsink).\n"
     "PINOUT (6-Pin Connector):\n"
     "A: Fuel Solenoid (+) | B: Fuel Solenoid (-) | C: Calibration Resistor / Ground\n"
     "D: Optical Sensor / Pump Cam Sync | E: Fuel Solenoid Closure Signal | F: PCM Fuel Command",
     "DIAGNOSTIC: Heat-soaked PMD causes hot stall/no-restart. Check calibration resistor (#5-#9) "
     "inside connector cavity; remote-mount PMD on cooler heatsink with thermal pad."),

    ("PINOUT", "GM-TBI-57", "PINOUT-TBI-SENSORS", "GM",
     "1988-1995 GM 5.7L TBI Engine Sensors (MAP, CTS, IAC, EST) Pinouts",
     "LOCATIONS & PINOUTS:\n"
     "MAP (Passenger firewall/intake bracket): A=Black/Wht Gnd, B=Light Grn Signal (1.0V idle / 4.5V key-on), C=Gray 5V Ref.\n"
     "CTS (Intake manifold front near thermostat): Yellow=Signal, Black=Ground (3,400 Ohms @ 70F, 185 Ohms @ 210F).\n"
     "IAC (Passenger side of TBI throttle body): A=Lt Blue/Wht, B=Lt Blue/Blk, C=Lt Grn/Wht, D=Lt Grn/Blk (40-80 Ohms per coil).\n"
     "EST Timing Connector (Passenger firewall near heater box): Single Tan/Black wire — unplug to set base timing (0 deg BTDC).",
     "DIAGNOSTIC: Always unplug single Tan/Black EST bypass connector before setting distributor base timing; "
     "clear Code 42 afterward."),
]

ENTRIES += [
    ("PINOUT", "HD-DIESEL-SENSORS", "PINOUT-BOSCH-FRP-VGT", "Cummins / Detroit / Bosch",
     "Heavy-Duty Common Rail FRP, VGT Actuator & DPF Delta-P Pinouts",
     "LOCATIONS & PINOUTS:\n"
     "Bosch Fuel Rail Pressure (FRP, driver-side rail): Pin 1=Sensor Gnd, Pin 2=Signal (0.5V @ 0 psi, ~1.0V idle, 4.5V max), Pin 3=+5V Ref.\n"
     "Holset/Cummins VGT Actuator (Turbocharger side, 4-Pin): Pin 1=+12V/+24V Batt, Pin 2=Chassis Gnd, Pin 3=J1939 CAN-H, Pin 4=J1939 CAN-L.\n"
     "DPF Differential Pressure Sensor (Above DPF canister): Pin A=Gnd, Pin B=+5V Ref, Pin C=Signal (0.5V-1.0V clean idle, >2.5V soot loaded).",
     "DIAGNOSTIC: VGT actuator runs on dedicated private J1939 CAN bus; verify 60 Ohms across Pins 3 & 4 "
     "and clean coolant/exhaust soot from actuator housing."),

    ("PINOUT", "MARINE-HARNESS", "PINOUT-MARINE-10P-14P", "Volvo Penta / MerCruiser / ABYC",
     "Marine Engine 10-Pin / 14-Pin Harness & ABYC Standard Wire Color Codes",
     "LOCATION: Rear/top of marine engine block (round cannon plug to helm).\n"
     "ABYC / MERCRUISER / VOLVO PENTA STANDARD COLORS:\n"
     "Red: +12V Unswitched Battery | Purple: +12V Ignition Switched | Black: Battery Ground (-)\n"
     "Yellow/Red: Starter Solenoid Crank | Gray: Tachometer Pulse | Tan: Water Temp Sender\n"
     "Light Blue: Oil Pressure Sender | Tan/Blue: Audio Warning Alarm | Brown/White: Trim Sender",
     "DIAGNOSTIC: Check voltage drop across round cannon plug pins if helm gauges flicker or starter clicks; "
     "apply dielectric grease after cleaning."),
]

def seed():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM fault_codes WHERE protocol = 'PINOUT' AND code LIKE 'PINOUT-%'")
    cur.executemany(
        "INSERT INTO fault_codes (protocol, system, code, manufacturer, description, probable_causes, service_action) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        ENTRIES,
    )
    cur.execute("INSERT INTO fault_fts(fault_fts) VALUES('rebuild')")
    conn.commit()
    total = cur.execute("SELECT COUNT(*) FROM fault_codes WHERE protocol='PINOUT'").fetchone()[0]
    conn.close()
    print(f"Packed {len(ENTRIES)} OEM component/pinout guides into diag.db (Total PINOUT entries: {total}).")

if __name__ == "__main__":
    seed()
