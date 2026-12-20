import os, sqlite3

DB_PATH = os.path.expanduser("~/DieselGodSuite/diag.db")

CLASS8_ENTRIES = [
    ("PINOUT", "CLASS8-DETROIT", "PINOUT-DD13-DD15", "Detroit Diesel (DD13 / DD15 / DD16)",
     "Detroit DD13 / DD15 MCM (120-Pin) & CPC4 Connector Pinout & Specs",
     "LOCATION: Driver-side engine block (MCM2.1) & cab dash/kick panel (CPC4).\n"
     "ASCII CONNECTOR VIEW (MCM 21-Pin Engine Harness & 31-Pin Vehicle):\n"
     "  Rail Pressure Sensor (3-Pin): [ 1:Gnd (Brn) | 2:Sig (Grn/Wht) | 3:+5V (Red/Yel) ]\n"
     "  Quantity Control Valve (2-Pin): [ 1:+24V/+12V (Pink) | 2:MCM PWM (Blu/Wht) ]\n"
     "  PT-CAN Backbone (MCM<->CPC): [ Twisted Yel/Grn = 60 Ohms key-off ]",
     "TEST SPECS: Rail sensor Pin 2 = ~0.5V key-on, ~1.0V idle, up to 4.5V WOT; "
     "QCV coil = 2.5-3.5 Ohms; check CPC4 Pin 1/2 battery feeds under load."),

    ("PINOUT", "CLASS8-CUMMINS", "PINOUT-CM2350-X15", "Cummins (ISX15 / X15 / ISL9 CM2350)",
     "Cummins CM2350 96-Pin OEM & Engine Harness Pinout & Aftertreatment",
     "LOCATION: Driver-side mid-block (CM2350 ECM) & right-frame SCR/DPF dosing module.\n"
     "ASCII CONNECTOR VIEW (CM2350 OEM 96-Pin Key Circuits):\n"
     "  OEM Power/Gnd: [ Pins 1,25,49,73 = +12V/+24V Unswitched | Pins 2,26,50,74 = Battery Gnd ]\n"
     "  Keyswitch Ign: [ Pin 28 = +12V/+24V Ign ] | J1939 Public: [ Pin 47=CAN-H (Yel), Pin 71=CAN-L (Grn) ]\n"
     "  Private Aftertreatment CAN: [ Pin 45=CAN-H, Pin 69=CAN-L (NOx / DEF / VGT) ]",
     "TEST SPECS: Verify 60 Ohms across both public J1939 (47/71) and private aftertreatment CAN (45/69); "
     "unplug NOx sensors one at a time if private CAN is shorted."),

    ("PINOUT", "CLASS8-PACCAR-VOLVO", "PINOUT-MX13-D13", "Paccar MX-13 & Volvo / Mack D13 / MP8",
     "Paccar MX-13 (PCI) & Volvo D13 / Mack MP8 (EMS) Connector Pinouts",
     "LOCATION: Driver-side block (MX-13 PCI & Volvo/Mack EMS).\n"
     "ASCII CONNECTOR VIEW (9-Pin Green Type 2 J1939 & Engine Sensors):\n"
     "  9-Pin Green J1939: [ C/D = J1939-1 (500k) | H/J = J1939-2 Chassis/Body (500k) ]\n"
     "  Volvo/Mack Unit Injectors (2-Pin): [ 1:High-Side Boost (~90V) | 2:Low-Side Cylinder Gnd ]\n"
     "  Paccar BPV (Backpressure Valve): [ 1:+12V | 2:Gnd | 3:CAN-H | 4:CAN-L ]",
     "TEST SPECS: 2016+ Paccar & Volvo/Mack use 500 kbps on Green 9-Pin Deutsch; "
     "check oil-in-harness wicking at Volvo/Mack valve cover pass-through connector."),

    ("PINOUT", "TRAILER-7WAY-ABS", "PINOUT-J560-7WAY", "SAE J560 Tractor-Trailer / Wabco / Bendix ABS",
     "Heavy-Duty 7-Way Tractor-Trailer (SAE J560) & Trailer ABS Power Pinout",
     "LOCATION: Front nosebox of semi-trailer / rear of tractor cab.\n"
     "ASCII FACE VIEW (SAE J560 7-Pin Trailer Receptacle):\n"
     "         [ 1: White (Ground) ]\n"
     "    [ 6: Brown ]       [ 2: Black ]\n"
     "         [ 7: Blue (ABS +12V) ]\n"
     "    [ 5: Green ]       [ 3: Yellow ]\n"
     "         [ 4: Red (Stop Lamps) ]\n"
     "CIRCUITS: 1=Wht Gnd | 2=Blk Clearance/Marker | 3=Yel Left Turn | 4=Red Stop/ABS Brake Sig | "
     "5=Grn Right Turn | 6=Brn Tail/License | 7=Blu Constant +12V AUX / Trailer ABS Power.",
     "DIAGNOSTIC: Trailer ABS ECU (Wabco/Bendix) gets primary +12V on Pin 7 (Blue) and backup power "
     "from Pin 4 (Red) when brake pedal is pressed; PLC4TRUCKS J2497 ABS dash lamp rides on Pin 7."),
]

def seed():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    codes = [e[2] for e in CLASS8_ENTRIES]
    cur.execute(f"DELETE FROM fault_codes WHERE code IN ({','.join('?'*len(codes))})", codes)
    cur.executemany(
        "INSERT INTO fault_codes (protocol, system, code, manufacturer, description, probable_causes, service_action) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)", CLASS8_ENTRIES
    )
    cur.execute("INSERT INTO fault_fts(fault_fts) VALUES('rebuild')")
    conn.commit()
    total = cur.execute("SELECT COUNT(*) FROM fault_codes WHERE protocol='PINOUT'").fetchone()[0]
    conn.close()
    print(f"Packed {len(CLASS8_ENTRIES)} Class 8 & Trailer ABS pinouts into diag.db (Total PINOUTs: {total}).")

if __name__ == "__main__":
    seed()
