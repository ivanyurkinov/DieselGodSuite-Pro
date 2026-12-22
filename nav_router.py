from voice_hook import marvin_say
from PySide6.QtWidgets import (
 QWidget, QHBoxLayout, QVBoxLayout, QLabel, QComboBox,
 QPushButton, QTextEdit, QLineEdit, QGroupBox
)
from PySide6.QtCore import Signal
from obd1_legacy_codes import lookup_legacy_code
from obd1_multi_bus import ChryslerSCIReader, JeepRenixReader

TREE = {
 "OBD-I (Pre-1996)": [
  "GM / Chevy (ALDL 8192/160)",
  "Chrysler / Dodge / Jeep (SCI 7812.5)",
  "Jeep / Renault (Renix 62.5k)",
  "Ford / Lincoln (EEC-IV Flash)"
 ],
 "OBD-II (1996+)": [
  "Generic OBD-II (ISO/PWM/VPW/CAN)",
  "Nissan / Infiniti (Enhanced CAN)"
 ],
 "Heavy Duty & Marine": [
  "SAE J1939 (Diesel Bus)",
  "NMEA 2000 (Marine Bus)"
 ],
 "Raw Bus & Pro": [
  "UDS / ISO-TP (ISO 14229)",
  "CAN Sniffer & Topology"
 ]
}

class LegacyMultiMakePanel(QWidget):
 def __init__(self, parent=None):
  super().__init__(parent)
  lay = QVBoxLayout(self)
  g1 = QGroupBox("OBD-I Code Decoder")
  h1 = QHBoxLayout(g1)
  self.sys_lbl = QLabel("Chrysler SCI")
  self.code_in = QLineEdit()
  self.code_in.setPlaceholderText("Code (e.g. 12, 32, 111)")
  btn1 = QPushButton("Decode")
  btn1.clicked.connect(self.decode)
  for w in (self.sys_lbl, self.code_in, btn1): h1.addWidget(w)
  lay.addWidget(g1)
  g2 = QGroupBox("Serial Bus Stream")
  h2 = QHBoxLayout(g2)
  self.port_in = QLineEdit("/dev/diag_kline")
  btn2 = QPushButton("Poll Live")
  btn2.clicked.connect(self.poll)
  for w in (QLabel("Port:"), self.port_in, btn2): h2.addWidget(w)
  lay.addWidget(g2)
  self.out = QTextEdit()
  self.out.setReadOnly(True)
  lay.addWidget(self.out)

 def set_system(self, name):
  self.sys_lbl.setText(name)
  self.out.append(f'[SELECTED]: {name}'); marvin_say(f'Switching to {name}.')
 def decode(self):
  c = self.code_in.text().strip()
  if c: msg = lookup_legacy_code(self.sys_lbl.text(), c); self.out.append(f'Code {c}: {msg}'); marvin_say(f'Code {c}. {msg}. How tragic.')

 def poll(self):
  s, p = self.sys_lbl.text().lower(), self.port_in.text().strip()
  try:
   if "renix" in s:
    r = JeepRenixReader(p); self.out.append(str(r.read_frame())); r.close()
   elif "chrysler" in s:
    r = ChryslerSCIReader(p); self.out.append(f"RPM raw: {r.poll(0x14)}"); r.close()
   else:
    self.out.append("Ford EEC-IV: Ground STI pin, turn key ON, read flashes.")
  except Exception as e:
   self.out.append(f"[ERR]: {e}")

class SuiteHierarchyBar(QWidget):
 route_changed = Signal(str, str)
 def __init__(self, parent=None):
  super().__init__(parent)
  h = QHBoxLayout(self)
  self.p_box, self.s_box = QComboBox(), QComboBox()
  self.p_box.addItems(list(TREE.keys()))
  for w in (QLabel("<b>Protocol:</b>"), self.p_box, QLabel("<b>System:</b>"), self.s_box): h.addWidget(w)
  h.addStretch()
  self.p_box.currentTextChanged.connect(self._p_chg)
  self.s_box.currentTextChanged.connect(lambda s: self.route_changed.emit(self.p_box.currentText(), s))
  self._p_chg(self.p_box.currentText())

 def _p_chg(self, p):
  self.s_box.blockSignals(True); self.s_box.clear(); self.s_box.addItems(TREE.get(p, [])); self.s_box.blockSignals(False)
  self.route_changed.emit(p, self.s_box.currentText())

class SuiteHierarchyBar(QWidget):
 route_changed = Signal(str, str)
 def __init__(self, parent=None):
  super().__init__(parent)
  h = QHBoxLayout(self)
  self.p_box, self.s_box = QComboBox(), QComboBox()
  self.p_box.addItems(list(TREE.keys()))
  for w in (QLabel("<b>Protocol:</b>"), self.p_box, QLabel("<b>System:</b>"), self.s_box): h.addWidget(w)
  h.addStretch()
  self.p_box.currentTextChanged.connect(self._p_chg)
  self.s_box.currentTextChanged.connect(lambda s: self.route_changed.emit(self.p_box.currentText(), s))
  self._p_chg(self.p_box.currentText())

 def _p_chg(self, p):
  self.s_box.blockSignals(True); self.s_box.clear(); self.s_box.addItems(TREE.get(p, [])); self.s_box.blockSignals(False)
  self.route_changed.emit(p, self.s_box.currentText())
