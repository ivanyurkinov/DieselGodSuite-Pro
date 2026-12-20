import os
import threading
from PySide6.QtCore import QObject, Signal

try:
    from google import genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

class AIDiagAssistant(QObject):
    response_ready = Signal(str)

    def __init__(self):
        super().__init__()
        self.api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        self.client = genai.Client(api_key=self.api_key) if (HAS_GENAI and self.api_key) else None

    def ask_async(self, user_prompt, bus_context=""):
        threading.Thread(target=self._worker, args=(user_prompt, bus_context), daemon=True).start()

    def _worker(self, user_prompt, bus_context):
        if not HAS_GENAI:
            self.response_ready.emit("Error: google-genai package not installed in environment.")
            return
        if not self.client:
            self.response_ready.emit("Error: GEMINI_API_KEY not set in launch.sh.")
            return

        sys_prompt = (
            "You are DieselGodSuite AI, an expert heavy-duty diesel, automotive, marine, and EV/e-bike "
            "CAN bus, SAE J1939, and ISO 14229 UDS diagnostic engineer. Give concise, actionable technical "
            "answers including hex service IDs, SPN/FMI breakdowns, or safe actuator test steps."
        )
        full_prompt = f"{sys_prompt}\n\n[LIVE BUS / UDS CONTEXT]\n{bus_context}\n\n[TECHNICIAN QUERY]\n{user_prompt}"
        try:
            resp = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=full_prompt,
            )
            self.response_ready.emit(resp.text or "(No response text returned)")
        except Exception as e:
            self.response_ready.emit(f"AI Request Error: {e}")

def analyze_part_image(api_key, image_path, extra_note=""):
    if not HAS_GENAI:
        return "Error: google-genai package not installed in ~/can-env."
    key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
    if not key:
        return "Error: Enter your GEMINI_API_KEY at the top of the 4. AI Agent tab."
    try:
        from google.genai import types
        client = genai.Client(api_key=key)
        with open(image_path, "rb") as f:
            img_bytes = f.read()
        prompt = (
            "You are a master heavy-duty diesel, automotive, and marine electrical technician. "
            "Analyze this component/connector photo and provide a Mitchell1-style field reference:\n"
            "1. PART & CONNECTOR ID: Read any stamped/molded OEM or aftermarket part numbers, codes, or connector family (Deutsch, Weather-Pack, Metri-Pack, Bosch, ALDL, Micro-C, etc.).\n"
            "2. COMPONENT LOCATOR: Describe what this part/connector does and its typical mounting location on the engine, transmission, chassis, or hull.\n"
            "3. TERMINAL PINOUT & WIRE COLORS: Provide a pin-by-pin table (Pin #, Circuit Function, Standard Wire Color, Expected Key-On / Running Multimeter Voltage or Ohm Value).\n"
            "4. DIAGNOSTIC TIP: Common failure mode and safe back-probe test step."
        )
        if extra_note:
            prompt += f"\n\n[TECHNICIAN NOTE / VEHICLE]: {extra_note}"
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"),
                prompt,
            ],
        )
        return resp.text or "(No analysis returned)"
    except Exception as e:
        return f"Vision Analysis Error: {e}"
