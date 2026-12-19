import os, glob, subprocess, threading

PIPER = os.path.expanduser("~/voice-env/bin/piper")
MODELS = glob.glob(os.path.expanduser("~/**/*ryan*.onnx"), recursive=True)
MODEL = MODELS[0] if MODELS else ""

def marvin_say(text):
 if not (os.path.exists(PIPER) and MODEL): return
 clean = "".join(c for c in str(text) if c.isalnum() or c in " .,!?-:")
 def _run():
  cmd = f'echo "{clean}" | "{PIPER}" --model "{MODEL}" --output_raw | aplay -r 22050 -f S16_LE -t raw -q'
  subprocess.run(cmd, shell=True)
 threading.Thread(target=_run, daemon=True).start()

import socket, time
VPY = os.path.expanduser("~/voice-env/bin/python")
DMN = os.path.expanduser("~/DieselGodSuite/voice_daemon.py")
def marvin_listen(sec=8):
 try:
  c = socket.create_connection(("127.0.0.1", 8765), timeout=sec+4)
  c.sendall(str(sec).encode()); r = c.recv(4096).decode(); c.close(); return r
 except OSError:
  subprocess.Popen([VPY, DMN]); time.sleep(2.5); return marvin_listen(sec)
