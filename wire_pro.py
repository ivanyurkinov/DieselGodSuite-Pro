import os, shutil
p = os.path.expanduser("~/DieselGodSuite/app.py")
shutil.copy(p, p + ".bak")
t = open(p).read()
t = "from pro_tools import ProToolsTab\n" + t
t = t.replace('self.tabs.addTab(t4, "4. AI Agent")', 'self.tabs.addTab(t4, "4. AI Agent"); self.pro = ProToolsTab(lambda: getattr(self.w, "bus", None), DB); self.tabs.addTab(self.pro, "5. Pro Suite")')
t = t.replace('self.tbl.scrollToBottom()', 'self.tbl.scrollToBottom()\n        try: self.pro.on_frame(int(idh, 16), bytes.fromhex(raw))\n        except Exception: pass')
open(p, "w").write(t)
print("[WIRED] 5. Pro Suite added to app.py")
