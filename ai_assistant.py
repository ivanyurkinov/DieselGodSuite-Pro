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
