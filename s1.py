import os, glob, sqlite3, cantools
c = sqlite3.connect(os.path.expanduser("~/DieselGodSuite/diag.db"))
c.executescript("DROP TABLE IF EXISTS fault_codes; DROP TABLE IF EXISTS can_signals; DROP TABLE IF EXISTS uds_routines; DROP TABLE IF EXISTS j1939_fmi; DROP TABLE IF EXISTS fault_fts; CREATE TABLE fault_codes(id INTEGER PRIMARY KEY, protocol TEXT, system TEXT, code TEXT, manufacturer TEXT, description TEXT, probable_causes TEXT, service_action TEXT); CREATE TABLE can_signals(id INTEGER PRIMARY KEY, source_dbc TEXT, can_id INT, msg_name TEXT, signal_name TEXT, start_bit INT, length INT, scale REAL, offset REAL, unit TEXT); CREATE TABLE uds_routines(id INTEGER PRIMARY KEY, manufacturer TEXT, ecu_name TEXT, tx_id TEXT, rx_id TEXT, service TEXT, did_or_rid TEXT, name TEXT, payload_hex TEXT, notes TEXT); CREATE TABLE j1939_fmi(fmi INT PRIMARY KEY, description TEXT, action TEXT); CREATE VIRTUAL TABLE fault_fts USING fts5(protocol, system, code, manufacturer, description, probable_causes, service_action, content='fault_codes', content_rowid='id');")
sigs = []
for f in glob.glob("/tmp/diag_sources/opendbc/**/*.dbc", recursive=True):
    try:
        db = cantools.database.load_file(f, strict=False)
        for m in db.messages:
            for s in m.signals: sigs.append((os.path.basename(f), m.frame_id, m.name, s.name, s.start, s.length, s.scale, s.offset, s.unit or ""))
    except Exception: pass
c.executemany("INSERT INTO can_signals VALUES(NULL,?,?,?,?,?,?,?,?,?)", sigs)
c.commit(); print("Signals:", len(sigs))
