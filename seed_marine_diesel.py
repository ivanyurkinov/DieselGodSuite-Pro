import sqlite3, os

DB_PATH = os.path.expanduser("~/DieselGodSuite/diag.db")

DIESEL_ENTRIES = [
    ("SPN-100-FMI-1", "J1939 SPN 100 FMI 1 - Engine Oil Pressure Low (Critical)",
     "Oil pressure below critical threshold. Check oil level, relief valve, sender wiring, or bearing clearance. Marine diesel rule of thumb: min 10 psi at hot idle, 40-60 psi at cruise RPM."),
    ("SPN-110-FMI-0", "J1939 SPN 110 FMI 0 - Engine Coolant Temp High (Severe)",
     "Coolant temp exceeded critical limit (>215F/102C). Marine sea-trial check: inspect raw-water sea strainer, impeller blades, heat exchanger bundle, and thermostat."),
    ("SPN-94-FMI-18", "J1939 SPN 94 FMI 18 - Fuel Delivery Pressure Moderately Low",
     "Fuel rail/lift pressure below target. Check Racor primary water-separator vacuum (<10 inHg clean), secondary spin-on filter, lift pump, and air intrusion in suction lines."),
    ("SPN-102-FMI-18", "J1939 SPN 102 FMI 18 - Intake Manifold / Boost Pressure Low",
     "Underboost condition. Check turbocharger wheel play/bind, wastegate actuator, charge-air cooler (aftercooler) boots/clamps, and exhaust backpressure."),
    ("SPN-168-FMI-1", "J1939 SPN 168 FMI 1 - Battery Potential / Power Input Low",
     "ECU supply voltage dropped below 11.5V (12V sys) or 23.0V (24V sys). Check alternator output, battery isolator/ACR, and corroded ground lugs."),
    ("SPN-97-FMI-15", "J1939 SPN 97 FMI 15 - Water in Fuel Indicator (WIF)",
     "Water detected in primary fuel separator bowl. Drain Racor/separator immediately; verify WIF sensor resistance and fuel tank breather vent."),
    ("MARINE-SEA-TRIAL", "Marine Diesel Sea-Trial Baseline Checklist",
     "1. WOT RPM Check: Engine must reach rated WOT RPM (+/- 50 rpm) loaded; under-propping overspeeds, over-propping overloads EGTs. 2. Raw Water Temp Delta: Riser/elbow temp should stay <120F at cruise. 3. Crankcase Blow-by: Check breather mist/manometer."),
    ("VOLVO-MID128-PSID96", "Volvo Penta D4/D6/D9/D13 Common Rail Pressure Deviation",
     "MID 128 PSID 96: Rail pressure unable to build or hold. Inspect MPROP fuel metering valve, rail pressure relief valve (PRV) leak-off, and injector return flow.")
]

def run():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%';")
    tables = [r[0] for r in cur.fetchall()]
    target = next((t for t in tables if any(k in t for k in ("diag","code","fts","kb"))), tables[0])
    cur.execute(f"PRAGMA table_info({target});")
    cols = [r[1] for r in cur.fetchall()]
    added = 0
    for code, title, desc in DIESEL_ENTRIES:
        cur.execute(f"SELECT 1 FROM {target} WHERE {cols[0]} = ?", (code,))
        if cur.fetchone(): continue
        vals = ([code, title, desc] + [""]*(len(cols)-3)) if len(cols)>=3 else [f"{code}: {title}", desc]
        cur.execute(f"INSERT INTO {target} VALUES ({','.join(['?']*len(cols))})", vals)
        added += 1
    conn.commit(); conn.close()
    print(f"[+] Added {added} marine/diesel entries to '{target}'.")

if __name__ == "__main__":
    run()
