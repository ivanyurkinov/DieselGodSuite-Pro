import time, struct, threading, can, isotp

bus = can.interface.Bus(channel="vcan0", interface="socketcan")
def j1939_loop():
    rpm = 850
    while True:
        rpm = 850 if rpm > 2400 else rpm + 75
        raw_rpm = int(rpm / 0.125)
        bus.send(can.Message(arbitration_id=0x0CF00400, data=struct.pack("<BBBHBBB", 0xFF, 0xFF, 45, raw_rpm, 0xFF, 0xFF, 0xFF), is_extended_id=True))
        bus.send(can.Message(arbitration_id=0x18FEEE00, data=[128, 85, 0, 0, 0, 0, 0, 0], is_extended_id=True))
        bus.send(can.Message(arbitration_id=0x18FEEF00, data=[90, 0, 0, 110, 0, 0, 0, 0], is_extended_id=True))
        time.sleep(0.5)

threading.Thread(target=j1939_loop, daemon=True).start()
sock = isotp.socket()
sock.bind("vcan0", address=isotp.Address(isotp.AddressingMode.Normal_11bits, txid=0x7E8, rxid=0x7E0))
print("Virtual ECU active on vcan0 (J1939 + UDS 0x7E0/0x7E8)...")
vin = b"1N6AA0EC5BN300001"
dtcs = bytearray([0x59, 0x02, 0xFF, 0x03, 0x00, 0x00, 0x2F])

while True:
    req = sock.recv()
    if not req: continue
    sid = req[0]
    if sid == 0x10: sock.send(bytes([0x50, req[1], 0x00, 0x32, 0x01, 0xF4]))
    elif sid == 0x3E and (len(req) < 2 or req[1] != 0x80): sock.send(b"\x7E\x00")
    elif sid == 0x27 and req[1] == 0x01: sock.send(b"\x67\x01\x12\x34")
    elif sid == 0x27 and req[1] == 0x02: sock.send(b"\x67\x02" if req[2:4] == b"\xED\xCB" else b"\x7F\x27\x35")
    elif sid == 0x22 and req[1:3] == b"\xF1\x90": sock.send(b"\x62\xF1\x90" + vin)
    elif sid == 0x2E and req[1:3] == b"\xF1\x90": vin = req[3:]; sock.send(b"\x6E\xF1\x90")
    elif sid == 0x2F: sock.send(b"\x6F" + req[1:4])
    elif sid == 0x31: sock.send(b"\x71" + req[1:4] + b"\x00")
    elif sid == 0x19: sock.send(bytes(dtcs))
    elif sid == 0x14: dtcs = bytearray([0x59, 0x02, 0xFF]); sock.send(b"\x54")
    else: sock.send(bytes([0x7F, sid, 0x11]))
