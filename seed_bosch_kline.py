import sqlite3
import os

DB_PATH = os.path.expanduser("~/DieselGodSuite/diag.db")

def seed_bosch_kline():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS encyclopedia (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            system TEXT,
            title TEXT,
            content TEXT
        )
    """)

    entries = [
        (
            "Protocol Specs",
            "Bosch K-Line / ISO 9141-2",
            "Bosch K-Line & L-Line Electrical & Handshake Specs",
            "12V single-wire bidirectional open-collector UART party line (ISO 9141 / ISO 14230 KWP2000). "
            "Idle state: ~12V (Vbat pulled up via 510 ohm resistor). Logic 0: <20% Vbat; Logic 1: >80% Vbat. "
            "5-Baud Slow Init: Tester pulls K-Line (and L-Line on pre-1995) low for 200ms start bit, sends ECU address "
            "(e.g., 0x33 for OBD-II, 0x01 Engine, 0x02 Trans) at 5 bits/sec. ECU responds at 10,400 baud with 0x55 sync byte "
            "plus Key Bytes KW1 & KW2. Tester inverts KW2 (~KW2) to lock 10,400 baud session."
        ),
        (
            "Connector Pinouts",
            "Bosch K-Line / OBD-II & VAG 2x2",
            "K-Line & L-Line Diagnostic Connector Pinouts",
            "16-Pin J1962 (OBD-II): Pin 7 = K-Line (Bidirectional Data), Pin 15 = L-Line (Unidirectional Wake-Up), "
            "Pin 4 = Chassis Ground, Pin 5 = Signal Ground, Pin 16 = +12V Battery. "
            "Pre-1996 Bosch / VAG 2x2: Black Connector Pin 1 = Ground, Pin 2 = +12V; White Connector Pin 1 = K-Line, Pin 2 = L-Line."
        ),
        (
            "Legacy Systems",
            "Bosch Motronic & Jetronic (1975–1995)",
            "Bosch Party-Line Multi-Module Addressing & Blink Fallback",
            "Developed from Bosch's 1975 low-voltage party-line diagnostic bus. Multiple ECUs (Motronic DME, EGS TCU, ABS) "
            "share the same K-Line bus and remain high-impedance until addressed by their specific 5-baud ID. "
            "Early LH-Jetronic 2.4 / Motronic 1.1–1.7 support both 10,400 baud K-Line serial and 2.5-second ground-trigger "
            "blink code output on the K/L diagnostic pin."
        )
    ]

    for cat, sys_name, title, content in entries:
        cur.execute("DELETE FROM encyclopedia WHERE title = ?", (title,))
        cur.execute(
            "INSERT INTO encyclopedia (category, system, title, content) VALUES (?, ?, ?, ?)",
            (cat, sys_name, title, content)
        )

    conn.commit()
    conn.close()
    print("✅ Bosch K-Line / ISO 9141-2 specs seeded into Encyclopedia Galactica (diag.db).")

if __name__ == "__main__":
    seed_bosch_kline()
