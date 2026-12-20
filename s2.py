import os, sqlite3, csv
c = sqlite3.connect(os.path.expanduser("~/DieselGodSuite/diag.db"))
wdb = "/tmp/diag_sources/dtc_db/data/dtc_codes.db"
if os.path.exists(wdb):
    wc = sqlite3.connect(wdb)
    for (t,) in wc.execute("SELECT name FROM sqlite_master WHERE type='table'"):
        cols = [x[1].lower() for x in wc.execute(f"PRAGMA table_info({t})")]
        if "code" in cols and "description" in cols:
            mc = "manufacturer" if "manufacturer" in cols else ("make" if "make" in cols else "'Generic'")
            sc = "category" if "category" in cols else ("system" if "system" in cols else "'Powertrain'")
            rows = [("OBD2", r[0] or "General", r[1], r[2] or "Generic", r[3], "", "") for r in wc.execute(f"SELECT {sc}, code, {mc}, description FROM {t}") if r[1] and r[3]]
            c.executemany("INSERT INTO fault_codes VALUES(NULL,?,?,?,?,?,?,?)", rows)
cp = "/tmp/diag_sources/obd_codes/obd-trouble-codes.csv"
if os.path.exists(cp):
    with open(cp, errors="ignore") as f:
        c.executemany("INSERT INTO fault_codes VALUES(NULL,?,?,?,?,?,?,?)", [("OBD2", "Powertrain", r[0].strip(), "Generic", r[1].strip(), "", "") for r in csv.reader(f) if len(r) >= 2 and r[0].strip()])
c.commit(); print("DTCs:", c.execute("SELECT COUNT(*) FROM fault_codes").fetchone()[0])
