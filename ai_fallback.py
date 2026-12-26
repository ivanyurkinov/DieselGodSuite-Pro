import os
import json
import urllib.request

CONTEXT_FILE = os.path.expanduser("~/DieselGodSuite/session_context.md")
OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "qwen2.5:3b"
CHAT_HISTORY = []
MAX_HISTORY_MSGS = 12

def load_session_context(max_chars=12000):
    base_rules = (
        "CRITICAL RULES: You are the lead DieselGodSuite diagnostic engineer working directly with Ivan on his "
        "Dell Latitude 7220 Rugged Extreme tablet (BackBox Linux/XFCE, PySide6). "
        "1. NEVER give generic filler or 'please provide more details' fluff. Answer directly using the hardware, pinouts, and files below.\n"
        "2. Remember everything said earlier in this conversation.\n"
        "3. When giving Linux commands, always wrap file writes in cat << 'EOF' blocks.\n\n"
    )
    if os.path.exists(CONTEXT_FILE):
        with open(CONTEXT_FILE, "r", encoding="utf-8", errors="ignore") as f:
            return base_rules + f.read()[:max_chars]
    return base_rules

def ask_local_ollama(prompt, context):
    global CHAT_HISTORY
    messages = [{"role": "system", "content": context}] + CHAT_HISTORY[-MAX_HISTORY_MSGS:] + [{"role": "user", "content": prompt}]
    payload = {
        "model": OLLAMA_MODEL,
        "stream": False,
        "keep_alive": "3m",
        "options": {
            "temperature": 0.3,
            "num_ctx": 4096
        },
        "messages": messages
    }
    req = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        reply = data.get("message", {}).get("content", "").strip()
        if reply:
            CHAT_HISTORY.append({"role": "user", "content": prompt})
            CHAT_HISTORY.append({"role": "assistant", "content": reply})
        return reply

def ask_engineer(prompt, api_key=""):
    global CHAT_HISTORY
    context = load_session_context()
    key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()

    if key:
        try:
            from google import genai
            from google.genai import types
            client = genai.Client(api_key=key)
            history_blob = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in CHAT_HISTORY[-MAX_HISTORY_MSGS:])
            full_input = f"[RECENT SESSION HISTORY]\n{history_blob}\n\n[CURRENT MESSAGE]\n{prompt}" if history_blob else prompt
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=full_input,
                config=types.GenerateContentConfig(
                    system_instruction=context
                )
            )
            if resp and resp.text:
                reply = resp.text.strip()
                CHAT_HISTORY.append({"role": "user", "content": prompt})
                CHAT_HISTORY.append({"role": "assistant", "content": reply})
                return f"[CLOUD ENGINEER]\n{reply}"
        except Exception as cloud_err:
            print(f"[AI Fallback] Cloud unavailable ({cloud_err}), switching to local Ollama...")

    try:
        reply = ask_local_ollama(prompt, context)
        return f"[OFFLINE ENGINEER - {OLLAMA_MODEL}]\n{reply}"
    except Exception as local_err:
        return f"[AI ERROR] Both Cloud and Local Ollama failed.\nLocal error: {local_err}"
