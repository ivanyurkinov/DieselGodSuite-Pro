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

VPY = os.path.expanduser("~/voice-env/bin/python")
def marvin_listen(sec=5):
 if not os.path.exists(VPY): return ""
 code = f"import sounddevice as sd,numpy as np;from faster_whisper import WhisperModel;a=sd.rec({sec}*16000,16000,1,'float32');sd.wait();m=WhisperModel('tiny.en',compute_type='int8');s,_=m.transcribe(a.flatten(),vad_filter=True);print(' '.join(x.text for x in s))"
 r = subprocess.run([VPY, "-c", code], capture_output=True, text=True)
 return r.stdout.strip()
