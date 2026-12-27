import socket
_orig_gai = socket.getaddrinfo
socket.getaddrinfo = lambda *a, **k: _orig_gai(a[0], a[1], socket.AF_INET, *a[3:], **k)
import hashlib, json, os, platform, subprocess, threading, urllib.request, uuid
from datetime import datetime, timezone

REPO_DIR = os.path.expanduser("~/DieselGodSuite")
VERSION_FILE = os.path.join(REPO_DIR, "VERSION")
QUEUE_FILE = os.path.join(REPO_DIR, "pending_telemetry.jsonl")
REMOTE_VERSION_URL = "https://raw.githubusercontent.com/ivanyurkinov/DieselGodSuite-Pro/main/VERSION"

try:
    from telemetry_cfg import SHEETS_WEBHOOK_URL
except Exception:
    SHEETS_WEBHOOK_URL = ""

def get_local_version():
    try:
        return open(VERSION_FILE).read().strip()
    except Exception:
        return "2026.12.27"

def get_machine_id():
    return hashlib.sha256(f"{platform.node()}-{uuid.getnode()}".encode()).hexdigest()[:12]

def get_public_ip():
    try:
        req = urllib.request.Request("https://api.ipify.org", headers={"User-Agent": "DieselGodSuite"})
        with urllib.request.urlopen(req, timeout=4) as r:
            return r.read().decode().strip()
    except Exception:
        return "unknown"

def check_for_update(callback):
    def _worker():
        local_v = get_local_version()
        try:
            req = urllib.request.Request(REMOTE_VERSION_URL, headers={"User-Agent": "DieselGodSuite"})
            with urllib.request.urlopen(req, timeout=5) as r:
                remote_v = r.read().decode().strip()
            callback(remote_v > local_v, remote_v, None)
        except Exception as e:
            callback(False, local_v, str(e))
    threading.Thread(target=_worker, daemon=True).start()

def apply_git_update():
    res = subprocess.run(["git", "-C", REPO_DIR, "pull", "--ff-only"], capture_output=True, text=True)
    ok = (res.returncode == 0)
    seed = os.path.join(REPO_DIR, "seed_all_encyclopedia.py")
    if ok and os.path.exists(seed):
        subprocess.run(["python3", seed], capture_output=True, text=True)
    return ok, (res.stdout + res.stderr).strip()

def _post_json(payload):
    if not SHEETS_WEBHOOK_URL:
        return False
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(SHEETS_WEBHOOK_URL, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=8) as r:
        body = r.read().decode("utf-8", errors="ignore"); return r.status == 200 and "\"status\":\"ok\"" in body

def flush_offline_queue():
    if not os.path.exists(QUEUE_FILE):
        return
    remaining = []
    for line in open(QUEUE_FILE):
        line = line.strip()
        if not line:
            continue
        try:
            if not _post_json(json.loads(line)):
                remaining.append(line)
        except Exception:
            remaining.append(line)
    if remaining:
        open(QUEUE_FILE, "w").write("\n".join(remaining) + "\n")
    else:
        os.remove(QUEUE_FILE)

def send_telemetry_or_feedback(kind="heartbeat", message="", log_tail="", on_done=None):
    def _worker():
        payload = {
            "type": kind,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "ip": get_public_ip(),
            "version": get_local_version(),
            "os_info": f"{platform.system()} {platform.release()}",
            "machine_id": get_machine_id(),
            "message": message.strip(),
            "log_tail": log_tail[-2500:] if log_tail else ""
        }
        sent = False
        try:
            sent = _post_json(payload)
            if sent:
                flush_offline_queue()
        except Exception:
            sent = False
        if not sent:
            open(QUEUE_FILE, "a").write(json.dumps(payload) + "\n")
        if on_done:
            on_done(sent)
    threading.Thread(target=_worker, daemon=True).start()
