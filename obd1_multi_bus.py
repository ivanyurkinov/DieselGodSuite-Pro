import fcntl, struct, serial
TCGETS2, TCSETS2, BOTHER, CBAUD = 0x802C542A, 0x402C542B, 0o010000, 0o010017

def open_custom_baud(port, baud, timeout=0.5):
 s = serial.Serial(port, 9600, timeout=timeout)
 b = list(struct.unpack('IIIIB19sII', fcntl.ioctl(s.fd, TCGETS2, b'\x00'*44)))
 b[2] = (b[2] & ~CBAUD) | BOTHER
 b[6] = b[7] = baud
 fcntl.ioctl(s.fd, TCSETS2, struct.pack('IIIIB19sII', *b))
 return s

class ChryslerSCIReader:
 def __init__(self, port="/dev/diag_kline"):
  self.port, self.ser = port, None
 def poll(self, cmd):
  if not self.ser or not self.ser.is_open:
   self.ser = open_custom_baud(self.port, 7812, 0.4)
  self.ser.reset_input_buffer()
  self.ser.write(bytes([cmd]))
  r = self.ser.read(2)
  return r[1] if len(r)==2 else None
 def close(self):
  if self.ser: self.ser.close()

class JeepRenixReader:
 def __init__(self, port="/dev/diag_kline"):
  self.port, self.ser = port, None
 def read_frame(self):
  if not self.ser or not self.ser.is_open:
   self.ser = open_custom_baud(self.port, 62500, 0.5)
  self.ser.reset_input_buffer()
  raw = self.ser.read(64)
  i = raw.find(b'\xff')
  if i == -1 or len(raw)-i < 25:
   return {"status": "No 0xFF sync", "len": len(raw)}
  f = raw[i:i+30]
  return {
   "MAP_kPa": round(f[2]*0.369+10.3, 1),
   "CTS_C": round(f[3]*0.625-40, 1),
   "IAT_C": round(f[4]*0.625-40, 1),
   "Batt_V": round(f[5]*0.0625, 2),
   "TPS_pct": round(f[7]/2.55, 1)
  }
 def close(self):
  if self.ser: self.ser.close()
