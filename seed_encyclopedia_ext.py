import sqlite3, os
DB = os.path.expanduser("~/DieselGodSuite/diag.db")

EXT_SPNS = [
    ("SPN 161", "SAE J1939 TRANS", "Transmission Input Shaft Speed (Turbine RPM)", "Check turbine speed sensor (TSS) resistance, tone wheel, and harness to TCU."),
    ("SPN 177", "SAE J1939 TRANS", "Transmission Oil Temperature (TFT)", "Normal 160-200F; >250F triggers limp mode. Check cooler flow, bypass valve, and TFT thermistor."),
    ("SPN 523", "SAE J1939 TRANS", "Transmission Current Gear", "Commanded/attained gear ratio mismatch indicates clutch slip or shift solenoid failure."),
    ("SPN 524", "SAE J1939 TRANS", "Transmission Selected Gear", "Verify shift selector / range switch (PRNDL) CAN broadcast or discrete inputs."),
    ("SPN 734", "SAE J1939 TRANS", "Transmission Solenoid Valve #1 (Shift Solenoid A / PCS1)", "Check shift solenoid coil resistance (20-40 ohms standard, 3-6 ohms PWM) and TCU high-side driver."),
    ("SPN 735", "SAE J1939 TRANS", "Transmission Solenoid Valve #2 (Shift Solenoid B / PCS2)", "Check shift solenoid B coil continuity, harness chafing, and valve body bore sticking."),
    ("SPN 736", "SAE J1939 TRANS", "Transmission Solenoid Valve #3 (TCC Lockup Solenoid)", "Torque converter clutch lockup. Check TCC solenoid coil, brake switch release signal, and line pressure."),
    ("SPN 737", "SAE J1939 TRANS", "Transmission Solenoid Valve #4 (EPC / Line Pressure Control)", "Main line pressure control solenoid. Open circuit defaults to max line pressure (harsh shifts)."),
    ("SPN 116", "SAE J1939 BRAKE", "Brake Application Pressure", "Primary air brake treadle pressure sensor. Check air supply and 5V transducer circuit."),
    ("SPN 117", "SAE J1939 BRAKE", "Brake Primary Air Tank Pressure", "Verify wet/primary tank pressure (>100 psi) and low-air warning switch."),
    ("SPN 789", "SAE J1939 ABS", "Wheel Sensor ABS Axle 1 Left", "Check WSS air gap (push sensor against exciter ring until contact), coil ~1000-1800 ohms."),
    ("SPN 790", "SAE J1939 ABS", "Wheel Sensor ABS Axle 1 Right", "Check WSS air gap, damaged tone ring teeth, and twisted-pair ABS harness."),
    ("SPN 2440", "SAE J1939 GEN", "Generator Average AC RMS Voltage", "Marine/auxiliary genset output voltage. Check AVR excitation, brush slip rings, and sense fuses."),
    ("SPN 2444", "SAE J1939 GEN", "Generator Average AC Frequency (Hz)", "Target 60.0 Hz (US) / 50.0 Hz (EU). Low Hz under load = fuel/air restriction or governor droop.")
]
EXT_OBD1 = [
    ("GM-14", "GM OBD-I / ALDL", "Code 14 - Coolant Temp (ECT) Signal High (Shorted)", "ECT sensor or yellow signal wire shorted to ground (-40F reading)."),
    ("GM-16", "GM OBD-I / ALDL", "Code 16 - System Voltage Out of Range (<9V or >16V)", "Check alternator voltage regulator, battery connections, and ECM/TCM ignition feed."),
    ("GM-23", "GM OBD-I / ALDL", "Code 23 - Intake Air Temp (IAT/MAT) Signal Low", "Open IAT sensor circuit (-40F). Check 2-pin manifold/airbox sensor."),
    ("GM-25", "GM OBD-I / ALDL", "Code 25 - Intake Air Temp (IAT/MAT) Signal High", "Shorted IAT sensor or harness wire."),
    ("GM-34", "GM OBD-I / ALDL", "Code 34 - MAP Sensor Signal Voltage Low (High Vacuum)", "Check 5V reference, signal wire open/shorted to ground, or faulty MAP sensor."),
    ("GM-35", "GM OBD-I / ALDL", "Code 35 - Idle Air Control (IAC) Error", "Check IAC pintle carbon buildup, 4-wire stepper coils (~40-80 ohms per pair), and vacuum leaks."),
    ("GM-51", "GM OBD-I / ALDL", "Code 51 - PROM / MEMCAL Calibration Error", "Reseat MEMCAL chip in ECM/TCM carrier or check for bent pins/corrupted EPROM."),
    ("GM-53", "GM OBD-I / ALDL", "Code 53 - System Overvoltage (>17.1V)", "Check alternator internal regulator failure; can cause 4L80E TCM limp mode."),
    ("GM-54", "GM OBD-I / ALDL", "Code 54 - Fuel Pump Circuit Low Voltage", "Check fuel pump relay, oil pressure backup switch, and pump fuse."),
    ("GM-66", "GM OBD-I / ALDL", "Code 66 - 3-2 Control Solenoid / Shift Solenoid Circuit (4L80E/4L60E)", "Inspect internal transmission wiring harness, pass-through connector, and solenoid resistance."),
    ("GM-68", "GM OBD-I / ALDL", "Code 68 - Transmission Component Slipping (4L80E/4L60E)", "Input/output speed ratio out of spec. Check fluid level, line pressure, and clutch pack wear."),
    ("GM-72", "GM OBD-I / ALDL", "Code 72 - Vehicle Speed Sensor (VSS) Loss (4L80E/4L60E)", "No output shaft speed signal to TCM; transmission defaults to 2nd gear limp mode."),
    ("FORD-14-211", "Ford EEC-IV", "Code 14 / 211 - PIP (Profile Ignition Pickup) Circuit Fault", "Check distributor Hall-effect stator/PIP sensor and TFI ignition module."),
    ("FORD-15-511", "Ford EEC-IV", "Code 15 / 511 - EEC-IV ROM / Keep-Alive Memory Failure", "Check pin 1 KAPWR +12V battery memory feed to PCM."),
    ("FORD-22-126", "Ford EEC-IV", "Code 22 / 126 - MAP / BARO Sensor Out of Self-Test Range", "Check vacuum line to MAP sensor and verify ~159 Hz frequency at idle."),
    ("FORD-32-328", "Ford EEC-IV", "Code 32 / 328 - EVP / EGR Closed Voltage Lower Than Expected", "Check EGR valve seating (carbon held open) and EVP sensor."),
    ("FORD-67-522", "Ford EEC-IV", "Code 67 / 522 - Neutral Drive Switch (NDS) / MLP Sensor Fault", "Place trans in Park/Neutral during KOEO test; check Manual Lever Position sensor."),
    ("CHRYSLER-11", "Chrysler SCI", "Code 11 - Timing Belt Skipped / No Crank-Cam Sync", "Check distributor/cam sensor sync and crankshaft position sensor."),
    ("CHRYSLER-15", "Chrysler SCI", "Code 15 - No Vehicle Speed Sensor (VSS) Signal", "Check transmission speed sensor drive gear and 3-wire Hall sensor."),
    ("CHRYSLER-22", "Chrysler SCI", "Code 22 - Coolant Temp Sensor Voltage High or Low", "Check 2-wire ECT sensor and 5V supply."),
    ("CHRYSLER-24", "Chrysler SCI", "Code 24 - Throttle Position Sensor Voltage High or Low", "Verify smooth 0.5V-4.5V sweep on TPS signal wire."),
    ("CHRYSLER-41", "Chrysler SCI", "Code 41 - Generator Field Not Switching Properly", "Check alternator field brushes, ASD relay, and PCM voltage regulator driver.")
]
def run():
    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS obd1_codes (code TEXT, system TEXT, title TEXT, description TEXT)")
    for code, mfg, title, desc in EXT_SPNS:
        c.execute("INSERT OR REPLACE INTO fault_codes (code, manufacturer, description, probable_causes, service_action) VALUES (?,?,?,?,?)", (code, mfg, title, desc, ""))
    for code, sys_name, title, desc in EXT_OBD1:
        c.execute("DELETE FROM obd1_codes WHERE code=?", (code,))
        c.execute("INSERT INTO obd1_codes VALUES (?,?,?,?)", (code, sys_name, title, desc))
        c.execute("INSERT OR REPLACE INTO fault_codes (code, manufacturer, description, probable_causes, service_action) VALUES (?,?,?,?,?)", (code, sys_name, title, desc, ""))
    try: c.execute("INSERT INTO fault_fts(fault_fts) VALUES('rebuild')")
    except Exception: pass
    conn.commit(); conn.close()
    print(f"[+] Packed {len(EXT_SPNS)} Trans/ABS/Gen SPNs + {len(EXT_OBD1)} OBD-I codes into diag.db!")

if __name__ == "__main__": run()
