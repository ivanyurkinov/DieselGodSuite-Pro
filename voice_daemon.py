import socket, sounddevice as sd, numpy as np
from faster_whisper import WhisperModel

m = WhisperModel("tiny.en", compute_type="int8")
srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("127.0.0.1", 8765))
srv.listen(1)
print("VOICE DAEMON READY")
while True:
 conn, _ = srv.accept()
 sec = int(conn.recv(16).decode().strip() or "8")
 a = sd.rec(sec * 16000, 16000, 1, "float32")
 sd.wait()
 s, _ = m.transcribe(a.flatten(), vad_filter=True)
 txt = " ".join(x.text for x in s).strip()
 conn.sendall(txt.encode())
 conn.close()
