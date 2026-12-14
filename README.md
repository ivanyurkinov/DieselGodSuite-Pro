# DieselGodSuite Pro — Field Operator Manual
Offline industrial, heavy-duty diesel, marine, and automotive CAN/J1939/UDS diagnostic suite for Linux.

## 1. Hardware & Connector Pinouts
- **J1939 Heavy-Duty (9-Pin Deutsch HD10-9-1939P):** Pin A = Ground, Pin B = +12V/+24V Battery, Pin C = CAN-H, Pin D = CAN-L (250 kbps / 500 kbps).
- **OBD-II Automotive (16-Pin J1962):** Pin 4/5 = Ground, Pin 6 = CAN-H, Pin 14 = CAN-L, Pin 16 = +12V Battery (500 kbps).
- **Termination:** Enable the 120-ohm resistor on your CANable 2.0 **only** for bench testing; leave it **OFF** when tapping a live vehicle backbone (which already measures ~60 ohms).

## 2. Installation & Interface Bring-Up
```bash
git clone https://github.com/ivanyurkinov/DieselGodSuite-Pro.git ~/DieselGodSuite
cd ~/DieselGodSuite && python3 -m venv ~/can-env
~/can-env/bin/pip install -r requirements.txt
# SLCAN / CANable 2.0 (-s5 = 250 kbps J1939 | -s6 = 500 kbps OBD-II):
sudo slcand -o -c -s5 /dev/ttyACM0 can0 && sudo ip link set up can0
# Native gs_usb / Candlelight firmware:
sudo ip link set can0 up type can bitrate 250000
# Virtual bench lab (no hardware):
sudo modprobe vcan && sudo ip link add dev vcan0 type vcan && sudo ip link set up vcan0
./launch.sh
```

## 3. Using DieselGodSuite Pro
- **Connection Bar:** Select `can0` (or `vcan0`), keep `FD=false` for Classic CAN 2.0 / J1939, and click **Connect**.
- **Live Monitor & Gauges:** Decodes SAE J1939 PGNs (RPM, Torque, Boost, Rail Pressure, Coolant, Oil Pressure, DPF Delta-P, DEF Level) and persists custom gauge layouts in `dashboard.json`.
- **Offline Monster Database (`diag.db`):** Instant FTS5 search across 21,800+ OBD-II/OEM DTCs, J1939 SPN/FMI 0–31 definitions, NMEA 2000 PGNs, and 28,600+ OpenDBC signals by code, keyword, or CAN ID.
- **Bidirectional UDS (`0x22` / `0x2F` / `0x31`):** Send `10 03` (Extended Session) and keep `3E 00` (Tester Present) active before running DPF stationary regens, cylinder cutouts, VGT sweeps, or ABS bleeds.

## 4. Optional Online AI & Troubleshooting
- **Gemini AI Diagnostics (Optional):** Set `export GEMINI_API_KEY="your_key"` in your shell or paste it into the AI tab when online; all core diagnostics work 100% offline.
- **Interface Missing (`Device "can0" does not exist`):** Verify USB connection (`lsusb` / `ls /dev/ttyACM*`) and run `slcand` or `ip link set can0 up` before clicking Connect.
- **No Bus Traffic:** Turn key to **IGNITION ON**, verify CAN-H/CAN-L polarity, and match bitrate (`250000` vs `500000`).

## One-Click Installer
```bash
git clone https://github.com/ivanyurkinov/DieselGodSuite-Pro.git ~/DieselGodSuite
cd ~/DieselGodSuite && ./install.sh
```

## 5. Pro Suite Tools
- **Module Topology Scanner:** Sweeps 0x7E0–0x7E5 ECUs, reads VINs (0x22 0xF190), and exports CSV Health Reports.
- **Change-Finder Sniffer:** Highlights changing byte positions and masks static background bus traffic.
- **Guided Actuators:** Automates 0x10 0x03 + 0x3E 0x00 before running UDS routines.
