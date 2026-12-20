import sqlite3, os
DB = os.path.expanduser("~/DieselGodSuite/diag.db")

J1939_SPNS = [
    ("SPN 27", "SAE J1939", "EGR Valve 1 Position (%)", "Check EGR valve actuator, position sensor 5V supply, and carbon sticking."),
    ("SPN 51", "SAE J1939", "Engine Throttle Valve 1 Position (%)", "Intake throttle / air-shutoff flap. Check actuator motor, linkage, and soot buildup."),
    ("SPN 84", "SAE J1939", "Wheel-Based Vehicle Speed (VSS)", "Check tailshaft/output VSS sensor, air gap (0.020-0.040 in), and ABS wheel speed broadcast."),
    ("SPN 91", "SAE J1939", "Accelerator Pedal Position 1 (APP)", "Check dual-track pedal potentiometer 5V ref, sensor grounds, and idle validation switch."),
    ("SPN 94", "SAE J1939", "Engine Fuel Delivery Pressure (Lift/Supply)", "Check primary Racor water-separator vacuum (<10 inHg), secondary filter, lift pump, and air leaks."),
    ("SPN 97", "SAE J1939", "Water in Fuel Indicator (WIF)", "Drain primary fuel/water separator bowl immediately; check WIF probe wiring."),
    ("SPN 98", "SAE J1939", "Engine Oil Level", "Check dipstick level, oil pan level sensor resistance, and vessel/truck pitch angle."),
    ("SPN 100", "SAE J1939", "Engine Oil Pressure", "Critical! Verify mechanical gauge vs sensor. Marine/HD diesel rule: >10 psi hot idle, 40-65 psi cruise."),
    ("SPN 102", "SAE J1939", "Engine Intake Manifold #1 Pressure (Boost)", "Check MAP/boost sensor port for soot plugging, CAC boots/clamps, wastegate/VGT, and exhaust leaks."),
    ("SPN 105", "SAE J1939", "Engine Intake Manifold 1 Temperature (IAT)", "Check charge-air cooler efficiency (raw-water aftercooler fouling on marine diesels) and IAT sensor."),
    ("SPN 108", "SAE J1939", "Barometric Pressure", "Ambient pressure sensor (often internal to ECM). Used for altitude/boost compensation."),
    ("SPN 110", "SAE J1939", "Engine Coolant Temperature (ECT)", "Check coolant level, thermostat, fan clutch / marine raw-water impeller & heat exchanger."),
    ("SPN 111", "SAE J1939", "Engine Coolant Level", "Check surge tank level, capacitive probe fouling, and 5V/ground circuit."),
    ("SPN 157", "SAE J1939", "Engine Injector Metering Rail 1 Pressure", "High-pressure common rail. Check rail pressure sensor, PRV relief valve leak-off, FCA/MPROP, and injector return."),
    ("SPN 158", "SAE J1939", "Keyswitch Battery Potential", "Check ignition relay, keyswitch contacts, and ECM wake-up fuse."),
    ("SPN 164", "SAE J1939", "Engine Injection Control Pressure (ICP / HEUI)", "HEUI oil rail pressure. Check oil level/aeration, IPR valve O-rings/coil, and high-pressure oil pump."),
    ("SPN 168", "SAE J1939", "Battery Potential / Power Input 1", "Verify alternator charging (13.8-14.4V or 27.6-28.8V), clean battery lugs, and check ECM power/ground relays."),
    ("SPN 171", "SAE J1939", "Ambient Air Temperature", "Check front bumper/hull ambient temp sensor and harness."),
    ("SPN 174", "SAE J1939", "Engine Fuel Temperature 1", "High fuel temp (>160F) reduces fuel density/power; check fuel cooler (marine return cooler) and temp sensor."),
    ("SPN 175", "SAE J1939", "Engine Oil Temperature 1", "Check oil cooler bundle, thermostat bypass valve, and oil temp sensor."),
    ("SPN 190", "SAE J1939", "Engine Speed (Crankshaft RPM)", "Check crank position sensor (CKP) resistance, tone wheel debris, and air gap."),
    ("SPN 191", "SAE J1939", "Transmission Output Shaft Speed", "Check transmission tailshaft speed sensor; critical for Allison/4L80E shift scheduling."),
    ("SPN 411", "SAE J1939", "Engine EGR Differential Pressure", "Check EGR delta-P venturi ports for soot/condensation blockage."),
    ("SPN 412", "SAE J1939", "Engine EGR Temperature", "Check EGR cooler efficiency and exhaust gas temp sensor."),
    ("SPN 636", "SAE J1939", "Engine Position Sensor (Camshaft CMP)", "Check cam sensor sync with crank; causes long crank/no-start if open or out of phase."),
    ("SPN 639", "SAE J1939", "J1939 Network #1 (Primary Drivetrain CAN)", "Bus-off or high error rate. Key OFF: verify 60 ohms across CAN-H and CAN-L."),
    ("SPN 641", "SAE J1939", "Engine Variable Geometry Turbocharger (VGT) Actuator", "Check VGT actuator CAN comms, +12V/24V supply, coolant lines to actuator, and unison ring bind."),
    ("SPN 651", "SAE J1939", "Engine Injector Cylinder #01", "Check injector solenoid resistance (~0.5-1.5 ohms piezo/solenoid), pass-through harness, and high-side driver."),
    ("SPN 1209", "SAE J1939", "Engine Exhaust Gas Pressure (Backpressure)", "Check EBP sensor tube for soot plugging; plugged tube causes erratic VGT/regen behavior."),
    ("SPN 1761", "SAE J1939", "Aftertreatment 1 Diesel Exhaust Fluid (DEF) Tank Level", "Check DEF header level float/ultrasonic sensor and DEF quality."),
    ("SPN 3031", "SAE J1939", "Aftertreatment 1 DEF Tank Temperature", "Check DEF tank coolant heating valve/coil and temperature thermistor."),
    ("SPN 3216", "SAE J1939", "Aftertreatment 1 Intake NOx Sensor", "Engine-out NOx. Verify 12V/24V sensor power, J1939 aftertreatment bus, and probe soot fouling."),
    ("SPN 3226", "SAE J1939", "Aftertreatment 1 Outlet NOx Sensor", "Tailpipe NOx. Compare against Intake NOx during warm cruise to verify SCR catalyst conversion."),
    ("SPN 3242", "SAE J1939", "Aftertreatment 1 DPF Intake Gas Temperature", "DOC outlet / DPF inlet EGT probe. Verify reading matches ambient cold."),
    ("SPN 3251", "SAE J1939", "Aftertreatment 1 DPF Differential Pressure", "Check upstream/downstream delta-P hoses for melted rubber, water traps, or plugged ports."),
    ("SPN 3361", "SAE J1939", "Aftertreatment 1 DEF Dosing Unit / Injector", "Check dosing pump prime pressure, return line restriction, and crystallized DEF at injector nozzle."),
    ("SPN 3719", "SAE J1939", "Aftertreatment 1 DPF Soot Load Percent", "Calculated/measured soot %. High load triggers stationary regen request or engine derate."),
    ("SPN 4364", "SAE J1939", "Aftertreatment 1 SCR Conversion Efficiency", "Low NOx reduction. Test DEF concentration (32.5% urea), dosing quantity, and Outlet NOx sensor.")
]
FMI_LIST = [
    (0, "Data Valid But Above Normal Operational Range - Most Severe (Critical High)"),
    (1, "Data Valid But Below Normal Operational Range - Most Severe (Critical Low)"),
    (2, "Data Erratic, Intermittent Or Incorrect (Plausibility / Signal Noise)"),
    (3, "Voltage Above Normal, Or Shorted To High Source (>4.8V / Short to +Bat)"),
    (4, "Voltage Below Normal, Or Shorted To Low Source (<0.2V / Short to GND)"),
    (5, "Current Below Normal Or Open Circuit (Broken Wire / Unplugged Sensor)"),
    (6, "Current Above Normal Or Grounded Circuit (Driver Shorted to Ground)"),
    (7, "Mechanical System Not Responding Or Out Of Adjustment (Stuck Valve / Actuator)"),
    (8, "Abnormal Frequency Or Pulse Width Or Period (Speed/PWM Sensor Glitch)"),
    (9, "Abnormal Update Rate (CAN Message Timeout / Missing Module Broadcast)"),
    (10, "Abnormal Rate Of Change (Sensor Signal Spiking / Jumping Too Fast)"),
    (11, "Root Cause Not Known"),
    (12, "Bad Intelligent Device Or Component (Internal Sensor/Module Failure)"),
    (13, "Out Of Calibration (Requires Zero/Trim Calibration Routine)"),
    (14, "Special Instructions (Manufacturer Specific Condition)"),
    (15, "Data Valid But Above Normal Operating Range - Least Severe (Warning High)"),
    (16, "Data Valid But Above Normal Operating Range - Moderately Severe (Derate High)"),
    (17, "Data Valid But Below Normal Operating Range - Least Severe (Warning Low)"),
    (18, "Data Valid But Below Normal Operating Range - Moderately Severe (Derate Low)"),
    (19, "Received Network Data In Error (CAN Signal Marked Invalid / 0xFE)"),
    (20, "Data Drifted High (Sensor Bias Offset High)"),
    (21, "Data Drifted Low (Sensor Bias Offset Low)"),
    (31, "Condition Exists (Status Flag / Discrete Fault Active)")
]

def run():
    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS j1939_fmi (fmi INTEGER PRIMARY KEY, description TEXT, action TEXT)")
    for code, mfg, title, desc in J1939_SPNS:
        c.execute("INSERT OR REPLACE INTO fault_codes (code, manufacturer, description, probable_causes, service_action) VALUES (?,?,?,?,?)", (code, mfg, title, desc, ""))
    for fmi, desc in FMI_LIST:
        c.execute("INSERT OR REPLACE INTO j1939_fmi VALUES (?,?,?)", (fmi, desc, "Verify wiring/sensor per FMI mode."))
        c.execute("INSERT OR REPLACE INTO fault_codes (code, manufacturer, description, probable_causes, service_action) VALUES (?,?,?,?,?)", (f"FMI {fmi}", "SAE J1939 FMI", desc, "Standard SAE J1939 Failure Mode Identifier.", ""))
    try: c.execute("INSERT INTO fault_fts(fault_fts) VALUES('rebuild')")
    except Exception: pass
    conn.commit(); conn.close()
    print(f"[+] Packed {len(J1939_SPNS)} J1939 SPNs + {len(FMI_LIST)} FMI modes into diag.db!")

if __name__ == "__main__": run()
