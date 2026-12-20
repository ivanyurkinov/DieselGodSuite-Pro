import os, sqlite3

BASE = os.path.expanduser("~/DieselGodSuite")
DB_PATH = os.path.join(BASE, "diag.db")
DBC_PATH = os.path.join(BASE, "med_duty_j1939.dbc")

DBC_TEXT = """VERSION "1.0"
NS_ :
BS_:
BU_: ECM TCM ABS ACM IC

BO_ 2364539904 EEC1_Engine_Controller_1: 8 ECM
 SG_ EngineTorqueMode : 0|4@1+ (1,0) [0|15] "" Vector__XXX
 SG_ DriverDemandTorque : 8|8@1+ (1,-125) [-125|125] "%" Vector__XXX
 SG_ ActualEngineTorque : 16|8@1+ (1,-125) [-125|125] "%" Vector__XXX
 SG_ EngineSpeed_RPM : 24|16@1+ (0.125,0) [0|8031.875] "rpm" Vector__XXX

BO_ 2364540160 EEC2_Throttle_Load: 8 ECM
 SG_ AccelPedalPos1 : 8|8@1+ (0.4,0) [0|100] "%" Vector__XXX
 SG_ EnginePercentLoad : 16|8@1+ (1,0) [0|250] "%" Vector__XXX

BO_ 2566844926 ET1_Engine_Temps: 8 ECM
 SG_ EngineCoolantTemp : 0|8@1+ (1,-40) [-40|210] "degC" Vector__XXX
 SG_ FuelTemp1 : 8|8@1+ (1,-40) [-40|210] "degC" Vector__XXX
 SG_ EngineOilTemp : 16|16@1+ (0.03125,-273) [-273|1735] "degC" Vector__XXX

BO_ 2566844670 EFL_P1_Oil_Fuel_Pressure: 8 ECM
 SG_ FuelDeliveryPressure : 0|8@1+ (4,0) [0|1000] "kPa" Vector__XXX
 SG_ EngineOilPressure : 24|8@1+ (4,0) [0|1000] "kPa" Vector__XXX

BO_ 2566837760 IC1_Intake_Boost_EGT: 8 ECM
 SG_ DPF_Intake_Temp : 0|8@1+ (1,-40) [-40|210] "degC" Vector__XXX
 SG_ BoostPressure : 8|8@1+ (2,0) [0|500] "kPa" Vector__XXX
 SG_ IntakeManifoldTemp : 16|8@1+ (1,-40) [-40|210] "degC" Vector__XXX

BO_ 2364536579 ETC1_Aisin_Trans: 8 TCM
 SG_ TransOutputShaftSpeed : 8|16@1+ (0.125,0) [0|8031.875] "rpm" Vector__XXX
 SG_ TransInputShaftSpeed : 40|16@1+ (0.125,0) [0|8031.875] "rpm" Vector__XXX

BO_ 2566838275 TRF1_Trans_Fluids: 8 TCM
 SG_ TransOilPressure : 0|8@1+ (16,0) [0|4000] "kPa" Vector__XXX
 SG_ TransOilTemp : 32|16@1+ (0.03125,-273) [-273|1735] "degC" Vector__XXX

BO_ 2566816256 AT1T1I_DEF_Tank: 8 ACM
 SG_ DEF_Tank_Level : 0|8@1+ (0.4,0) [0|100] "%" Vector__XXX
 SG_ DEF_Tank_Temp : 8|8@1+ (1,-40) [-40|210] "degC" Vector__XXX

BO_ 2566832896 AT1IG1_DPF_Soot_Ash: 8 ACM
 SG_ DPF_Soot_Load_Pct : 0|8@1+ (0.4,0) [0|100] "%" Vector__XXX
 SG_ DPF_Ash_Load_Pct : 8|8@1+ (0.4,0) [0|100] "%" Vector__XXX
"""

MED_DUTY_ENTRIES = [
    ("J1939", "MED-DUTY-BUS", "MED-DUTY-OVERVIEW", "Hino / Fuso / Isuzu / Nissan UD",
     "Medium-Duty Cab-Over Diagnostic Bus & Pinout Guide (2008+)",
     "CONNECTOR: 16-Pin OBD-II (under dash) AND/OR 9-Pin Deutsch J1939 (driver kick panel).\n"
     "BITRATES: Hino J05E/J08E & Isuzu 4HK1/6HK1 = 250 kbps J1939 (Pins C/D) + 500 kbps OBD-II (Pins 6/14).\n"
     "Mitsubishi Fuso 4P10 & Nissan UD GH7/GH11 = 500 kbps CAN (OBD-II Pins 6/14; some Fuso use 500 kbps on 9-pin).",
     "SCAN SETUP: Try CAN 500 kbps on OBD-II Pins 6 & 14 first; if no traffic, switch to 250 kbps on 9-Pin Deutsch Pins C & D."),

    ("OBD-II", "HINO-J05E-J08E", "P2002-HINO", "Hino (155 / 195 / 268 / 338)",
     "Hino J05E / J08E DPF Efficiency Below Threshold / Soot Overload",
     "CAUSES: Clogged DPR (Diesel Particulate Reduction) filter, failed differential pressure sensor, "
     "5th hydrocarbon injector (exhaust fuel doser) plugged, or stuck EGR valve.",
     "ACTION: Check DPF Differential Pressure (SPN 3251) at idle (<1.5 kPa clean); clean 5th injector nozzle and run DPR Stationary Regen."),

    ("OBD-II", "ISUZU-4HK1-6HK1", "P0087-ISUZU", "Isuzu NPR / NQR / NRR / FTR",
     "Isuzu 4HK1 (5.2L) / 6HK1 (7.8L) Fuel Rail Pressure Too Low",
     "CAUSES: Plugged chassis water separator or engine fuel filter, air suction on suction line, "
     "worn SCV (Suction Control Valve) on Denso HP3/HP4 pump, or high injector return leak-off.",
     "ACTION: Prime hand pump until firm; command SCV test and check desired vs. actual rail pressure (SPN 157; ~30-35 MPa idle)."),

    ("OBD-II", "FUSO-4P10-DUONIC", "P2463-FUSO", "Mitsubishi Fuso FE / FG (4P10)",
     "Mitsubishi Fuso 4P10 DPF Soot Accumulation / Duonic Limp Mode",
     "CAUSES: Interrupted parked regens, failed exhaust gas temp sensor (EGT 1/2/3), "
     "or BlueTec DEF dosing crystallization.",
     "ACTION: Verify EGT sensors read ambient cold; check SPN 3719 soot load and perform manual DPF regen + oil dilution reset."),

    ("OBD-II", "NISSAN-UD-GH7", "P20EE-UD", "Nissan UD (1800 / 2000 / 2600 / 3300)",
     "Nissan UD GH7 / GH11 SCR NOx Catalyst Efficiency Below Threshold",
     "CAUSES: Degraded DEF fluid (<32.5% urea), plugged DEF dosing injector, upstream/downstream NOx sensor drift, "
     "or exhaust leak before SCR catalyst.",
     "ACTION: Test DEF refractometer (32.5%), inspect DEF dosing tip for white crystal buildup, and check SPN 3216 / 3226 NOx readings."),

    ("PINOUT", "AISIN-TRANS", "PINOUT-AISIN-450-43LE", "Aisin Seiki (Isuzu / Fuso / UD / Hino)",
     "Aisin 450-43LE / A465 / 6-Speed Medium-Duty Transmission Connector Pinout",
     "LOCATION: Passenger-side transmission case main harness plug & TCM behind passenger kick panel.\n"
     "KEY CIRCUITS: Shift Solenoids S1 & S2 (11-15 Ohms), Lockup Solenoid SLU (11-15 Ohms), "
     "Line Pressure Control SLT (5.0-5.6 Ohms), ATF Temp Sensor (2.5 kOhm @ 68F / 300 Ohm @ 176F).",
     "DIAGNOSTIC: Check TCM +12V battery/ignition feeds and case ground before condemning solenoids; "
     "note that Isuzu/Fuso/UD share Aisin automatic hardware with brand-specific TCM pinouts."),
]

def run():
    with open(DBC_PATH, "w") as f:
        f.write(DBC_TEXT.strip() + "\n")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM can_signals WHERE source_dbc = 'med_duty_j1939.dbc'")
    sigs = [
        ("med_duty_j1939.dbc", 0x0CF00400, "EEC1", "EngineSpeed_RPM", 24, 16, 0.125, 0.0, "rpm"),
        ("med_duty_j1939.dbc", 0x0CF00400, "EEC1", "ActualEngineTorque", 16, 8, 1.0, -125.0, "%"),
        ("med_duty_j1939.dbc", 0x0CF00300, "EEC2", "AccelPedalPos1", 8, 8, 0.4, 0.0, "%"),
        ("med_duty_j1939.dbc", 0x18FEEE00, "ET1", "EngineCoolantTemp", 0, 8, 1.0, -40.0, "degC"),
        ("med_duty_j1939.dbc", 0x18FEEF00, "EFL_P1", "EngineOilPressure", 24, 8, 4.0, 0.0, "kPa"),
        ("med_duty_j1939.dbc", 0x18FEF600, "IC1", "BoostPressure", 8, 8, 2.0, 0.0, "kPa"),
        ("med_duty_j1939.dbc", 0x0CF00203, "ETC1", "TransOutputShaftSpeed", 8, 16, 0.125, 0.0, "rpm"),
        ("med_duty_j1939.dbc", 0x18FEF803, "TRF1", "TransOilTemp", 32, 16, 0.03125, -273.0, "degC"),
        ("med_duty_j1939.dbc", 0x18FE5600, "AT1T1I", "DEF_Tank_Level", 0, 8, 0.4, 0.0, "%"),
        ("med_duty_j1939.dbc", 0x18FD7C00, "AT1IG1", "DPF_Soot_Load_Pct", 0, 8, 0.4, 0.0, "%"),
    ]
    cur.executemany(
        "INSERT INTO can_signals (source_dbc, can_id, msg_name, signal_name, start_bit, length, scale, offset, unit) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", sigs
    )
    codes = [e[2] for e in MED_DUTY_ENTRIES]
    cur.execute(f"DELETE FROM fault_codes WHERE code IN ({','.join('?'*len(codes))})", codes)
    cur.executemany(
        "INSERT INTO fault_codes (protocol, system, code, manufacturer, description, probable_causes, service_action) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)", MED_DUTY_ENTRIES
    )
    cur.execute("INSERT INTO fault_fts(fault_fts) VALUES('rebuild')")
    conn.commit()
    conn.close()
    print(f"Created {DBC_PATH} and packed {len(sigs)} signals + {len(MED_DUTY_ENTRIES)} Hino/Fuso/Isuzu/UD entries into diag.db!")

if __name__ == "__main__":
    run()

MED_DUTY_PINOUTS = [
    ("PINOUT", "HINO-J05E-J08E", "PINOUT-HINO-ECM", "Hino (155 / 195 / 268 / 338)",
     "Hino J05E / J08E Denso ECM, SCV & Injector Harness Pinout",
     "LOCATION: Passenger-side engine block (J08E) or cab-mounted ECM (155/195 COE).\n"
     "ASCII CONNECTOR VIEW (Denso 4-Pin Rail / SCV & 2-Pin Injectors):\n"
     "  FRP Sensor (3-Pin): [ 1:Gnd (Brn) | 2:Sig (Grn/Wht) | 3:+5V (Red/Yel) ]\n"
     "  SCV Pump Valve (2-Pin): [ 1:+24V/+12V (Blk/Red) | 2:ECM PWM Gnd (Wht/Blk) ]\n"
     "  DPR Diff Press (3-Pin): [ 1:+5V (Red) | 2:Sig (Yel) | 3:Gnd (Brn/Blk) ]",
     "TEST SPECS: SCV coil = 1.9-2.3 Ohms @ 68F; FRP Pin 2 = ~1.0V idle, 4.2V max; "
     "Injector solenoid coils = 0.45-0.85 Ohms (high-voltage piezo/EDU boost ~85V-110V)."),

    ("PINOUT", "ISUZU-4HK1-6HK1", "PINOUT-ISUZU-ECM", "Isuzu NPR / NQR / NRR / FTR",
     "Isuzu 4HK1 (5.2L) & 6HK1 (7.8L) Denso ECM, EDU & Rail Pinout",
     "LOCATION: ECM behind passenger seat/kick panel; EDU (Injector Driver) on left frame/engine bracket.\n"
     "ASCII CONNECTOR VIEW (Isuzu Cab Bulkhead & Rail Sensors):\n"
     "  FRP Sensor (3-Pin): [ 1:Gnd (Blk/Wht) | 2:Sig (Lt Grn) | 3:+5V Ref (Gray) ]\n"
     "  Cam/Crank Hall (3-Pin): [ 1:+12V/+5V (Red/Blk) | 2:Sig (Yel/Grn) | 3:Gnd (Brn) ]\n"
     "  Turbo VNT Actuator (4-Pin): [ 1:+12V (Red/Yel) | 2:Gnd (Blk) | 3:CAN-H (Wht) | 4:CAN-L (Blu) ]",
     "TEST SPECS: Check EDU +12V main fuse & chassis ground before diagnosing P0201-P0206 open injector codes; "
     "verify 60 Ohms across VNT CAN-H (Wht) and CAN-L (Blu)."),
]

MED_DUTY_PINOUTS += [
    ("PINOUT", "FUSO-4P10-DUONIC", "PINOUT-FUSO-4P10", "Mitsubishi Fuso FE / FG (4P10)",
     "Mitsubishi Fuso 4P10 Bosch EDC17 ECM & Duonic Transmission Pinout",
     "LOCATION: Driver-side cab rear wall / frame rail (Bosch EDC17) & Duonic 6-speed actuator.\n"
     "ASCII CONNECTOR VIEW (Bosch Common Rail & DEF Dosing):\n"
     "  Rail Pressure (3-Pin): [ 1:Gnd (Brn) | 2:Sig (Wht/Grn) | 3:+5V (Red/Blu) ]\n"
     "  Fuel Metering Unit (2-Pin): [ 1:+12V Ign (Blk/Yel) | 2:ECM PWM (Blu/Wht) ]\n"
     "  9-Pin J1939 / OBD-II: [ OBD Pin 6=CAN-H (Yel) | Pin 14=CAN-L (Grn) | Pin 16=+12V (Red) ]",
     "TEST SPECS: Bosch MPROP metering valve = 2.6-3.2 Ohms; EGT sensors = ~200 Ohms @ 68F (PTC type). "
     "Check frame-rail ground strap behind cab tilt latch for intermittent CAN loss."),

    ("PINOUT", "NISSAN-UD-GH7", "PINOUT-UD-GH7", "Nissan UD (1800 / 2000 / 2600 / 3300)",
     "Nissan UD GH7 / GH11 & J08E-Derived Engine / SCR Harness Pinout",
     "LOCATION: Passenger-side cab interior kick panel (EMS ECU) & right frame SCR/ACM box.\n"
     "ASCII CONNECTOR VIEW (UD Diagnostic & SCR NOx Bus):\n"
     "  9-Pin Deutsch (Kick Panel): [ A:Gnd (Blk) | B:+12V (Red) | C:CAN-H (Yel) | D:CAN-L (Grn) ]\n"
     "  NOx Sensor (4-Pin): [ 1:+24V/+12V (Red/Wht) | 2:Gnd (Blk) | 3:CAN-H (Wht) | 4:CAN-L (Blu) ]\n"
     "  DEF Dosing Valve (2-Pin): [ 1:+12V/+24V (Pink) | 2:ACM Ground Control (Org/Blk) ]",
     "TEST SPECS: DEF dosing injector coil = 12-16 Ohms; verify 60 Ohms across NOx sensor private CAN bus. "
     "Inspect cab-tilt harness flex loop for chafed yellow/green CAN wires."),
]

def seed_pinouts():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    codes = [e[2] for e in MED_DUTY_PINOUTS]
    cur.execute(f"DELETE FROM fault_codes WHERE code IN ({','.join('?'*len(codes))})", codes)
    cur.executemany(
        "INSERT INTO fault_codes (protocol, system, code, manufacturer, description, probable_causes, service_action) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)", MED_DUTY_PINOUTS
    )
    cur.execute("INSERT INTO fault_fts(fault_fts) VALUES('rebuild')")
    conn.commit()
    conn.close()
    print(f"Packed {len(MED_DUTY_PINOUTS)} medium-duty ASCII pinout & wiring diagrams into diag.db!")

if __name__ == "__main__":
    seed_pinouts()
