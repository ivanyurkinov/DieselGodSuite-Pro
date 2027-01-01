import socket, difflib, sounddevice as sd, numpy as np
from faster_whisper import WhisperModel

SHOP_VOCAB = (
    "DieselGodSuite, J1939, UDS, OBD-I, OBD-II, ALDL, CANable, SocketCAN, "
    "PID, DTC, Stanadyne DB2, Cummins, Detroit, Allison, Duramax, Powerstroke, "
    "glow plugs, fuel shutoff solenoid, rail pressure, boost, EGT, multimeter, pinout, "
    "read trouble codes, clear trouble codes, get live data, connect bus, disconnect bus, "
    "scan all modules, identify part, check engine."
)

KNOWN_COMMANDS = [
    "read trouble codes",
    "clear trouble codes",
    "get live data",
    "connect bus",
    "disconnect bus",
    "scan all modules",
    "identify part",
    "check engine",
]

def normalize_command(raw_text):
    cleaned = raw_text.strip()
    if not cleaned:
        return ""
    low = cleaned.lower().rstrip(".!?")
    matches = difflib.get_close_matches(low, KNOWN_COMMANDS, n=1, cutoff=0.78)
    if matches:
        return matches[0]
    return cleaned

m = WhisperModel("base.en", compute_type="int8")
srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("127.0.0.1", 8765))
srv.listen(1)
print("VOICE DAEMON READY (base.en + shop vocab)")
while True:
    conn, _ = srv.accept()
    sec = int(conn.recv(16).decode().strip() or "8")
    a = sd.rec(sec * 16000, 16000, 1, "float32")
    sd.wait()
    s, _ = m.transcribe(
        a.flatten(),
        beam_size=5,
        vad_filter=True,
        initial_prompt=SHOP_VOCAB,
        condition_on_previous_text=False,
    )
    raw_txt = " ".join(x.text for x in s).strip()
    final_txt = normalize_command(raw_txt)
    conn.sendall(final_txt.encode())
    conn.close()
