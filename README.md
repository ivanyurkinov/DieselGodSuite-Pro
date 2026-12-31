# DieselGodSuite Pro — Field Operator Manual
Offline industrial, heavy-duty diesel, marine, and automotive CAN/J1939/UDS diagnostic suite for Linux. and now windows!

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

---

## GM OBD-I ALDL Setup (1988–1995 Trucks & Vans)

### 1. Required Hardware
* **Adapter:** USB VAG-COM KKL cable (`CH340` or `FTDI`) paired with a **12-Pin GM ALDL to 16-Pin OBD-II adapter**. *(Note: CANable / Jhoinrch CAN transceivers do not support 8192-baud single-wire UART ALDL.)*
* **Linux Baud Lock:** `gm_aldl.py` automatically uses Linux `termios2` (`BOTHER`) ioctls so `CH340` adapters lock accurately onto **8192 baud**.

### 2. 12-Pin GM ALDL to 16-Pin OBD-II Pinout
Verify continuity with a multimeter before connecting:

| 12-Pin GM ALDL | Signal Function | 16-Pin OBD-II Target |
| :--- | :--- | :--- |
| **Pin A** (Top-Right) | Chassis / Signal Ground | **Pin 4 & Pin 5** (Ground) |
| **Pin B** (Next to A) | Diagnostic Test Enable | Jumper to **Pin A** for dash flash codes |
| **Pin M** (Bottom-Left) | **8192-Baud Serial Data** (4L80E TCM / 5.7L PCM) | **Pin 7** (K-Line on VAG-KKL) |
| **Pin G** or **Pin H** | +12V Battery (Powers KKL level shifter) | **Pin 16** (+12V Battery) |

*(Note: If your adapter routes GM Pin M to OBD-II Pin 9 instead of Pin 7, bridge Pin 7 and Pin 9.)*

### 3. Supported GM OBD-I Modules
* **Standalone 4L80E TCM (1991–1995 Mechanical 6.2L / 6.5L Diesel):** Select **`GM OBD-I ALDL - 4L80E TCM (8192)`** (Node `0xF2`) to stream pump-mounted TPS voltage/percentage, transmission fluid temp, input/output shaft RPM, commanded gear, and TCC lockup.
* **1994–1995 5.7L TBI + 4L60E PCM:** Select **`GM OBD-I ALDL - 5.7L + 4L60E (8192)`** (Node `0xF4`) to stream RPM, coolant temp, TPS voltage, MAP, and transmission fluid temp.
* **Offline Code Lookup:** Search `GM-OBD1`, `4L80E`, or `4L60E` in the Fault Database tab for all 47 GM 2-digit flash code definitions.

## Multi-Make OBD-I & Voice Assistant Controls
- **Protocol Hierarchy:** Use the top **Protocol -> System** dropdowns to switch between GM ALDL (8192/160 baud), Chrysler SCI (7812.5 baud), Jeep/Renault Renix (62,500 baud), Ford EEC-IV flash codes, OBD-II, J1939, and UDS.
- **Voice Input & Stand By:** Tap **Listen (8s)** in the AI Agent tab for an 8-second voice query via the warm local Whisper daemon, or toggle **Stand By** to pause listening silently while working.



## Field Reference: Diagnostic Connector Pinouts & Wiring

### 1. Standard 16-Pin OBD-II (J1962)
```text
      _______________________________
     /  1   2   3   4   5   6   7   8 \

    |  9  10  11  12  13  14  15  16   |
     \________________________________/
```
* **Pin 2:** SAE J1850 VPW / PWM (+) *(Older GM/Ford)*
* **Pin 4:** Chassis Ground
* **Pin 5:** Signal Ground
* **Pin 6:** CAN High (ISO 15765 / J2284) — *60Ω across Pins 6 & 14 with key off*
* **Pin 7:** ISO 9141-2 / KWP2000 K-Line *(VAG-COM KKL data line)*
* **Pin 10:** SAE J1850 PWM (-)
* **Pin 14:** CAN Low (ISO 15765 / J2284)
* **Pin 15:** ISO 9141-2 L-Line
* **Pin 16:** Battery Power (+12V Unswitched)

### 2. GM 12-Pin OBD-I (ALDL) & VAG-COM KKL Adapter Wiring
```text
     _______________________

    |  F   E   D   C   B   A |  <-- Top Row (Latch Side)
    |  G   H   J   K   L   M |  <-- Bottom Row
     \______________________/
```
* **Pin A:** Ground *(Connect to OBD-II Pins 4 & 5)*
* **Pin B:** Diagnostic Test Enable *(Jumper A + B with a paperclip to flash CEL codes)*
* **Pin E:** 160-Baud Serial Data *(Older 1980s ECMs)*
* **Pin M:** 8192-Baud Bidirectional Data *(1990s ECMs & Standalone 4L80E TCM — Connect to OBD-II Pin 7 K-Line)*
* **12V Power:** ALDL has no battery pin; pull +12V from the cigarette lighter/battery to **OBD-II Pin 16** to power the VAG-COM KKL transceiver.

### 3. Heavy-Duty 9-Pin Deutsch (SAE J1939 Type 1 / Type 2)
* **Pin A:** Battery Ground (-)
* **Pin B:** Unswitched Battery Power (+12V / +24V)
* **Pin C:** J1939 CAN High (+) *(Connect to CANable CAN_H)*
* **Pin D:** J1939 CAN Low (-) *(Connect to CANable CAN_L)*
* **Pin E:** J1939 Shield
* **Pin F:** J1708 / J1587 (+) *(Legacy Heavy-Duty Serial)*
* **Pin G:** J1708 / J1587 (-)

## Marine NMEA 2000 & Sea-Trial Connectivity (CANable 2.0)

Because **NMEA 2000** is electrically standard **250 kbps CAN 2.0B (29-bit extended frames)**, your CANable 2.0 connects directly to a vessel's Micro-C backbone without needing a proprietary marine gateway.

### 1. Micro-C 5-Pin to CANable Wiring

| Micro-C Wire Color | NMEA 2000 Signal | CANable 2.0 Target |
| :--- | :--- | :--- |
| **White** | `NET-H` (CAN High) | **CAN_H** |
| **Blue** | `NET-L` (CAN Low) | **CAN_L** |
| **Black** | `NET-C` (Ground) | **GND** |
| **Bare** | Drain / Shield | **GND / Shield** *(leave floating if noisy)* |
| **Red** | `NET-S` (+12V Backbone Power) | **DO NOT CONNECT** *(tape off safely)* |

### 2. Marine Field Precautions
* **Termination OFF:** Leave the CANable's 120-ohm terminating resistor **OFF** when tapping a live NMEA 2000 backbone (which already has two 120-ohm terminators measuring ~60 ohms across White & Blue).
* **Ground Loop Protection:** Run the diagnostic tablet on **battery power** (unplugged from shore-power AC chargers/inverters) when using a non-isolated USB-to-CAN adapter on a boat.

### 3. Linux Bring-Up & Simultaneous OpenCPN Sharing
Bring up `can0` at **250,000 bps** (`-s5`):
```bash
# SLCAN firmware:
sudo slcand -o -c -s5 /dev/ttyACM0 can0 && sudo ip link set up can0

# Native gs_usb / candleLight firmware:
sudo ip link set can0 up type can bitrate 250000
```
* In **DieselGodSuite**, select `can0`, set bitrate to `250000`, keep `FD=false`, and click **Connect** to decode live marine PGNs (`127488` Rapid Engine, `127489` Dynamic Engine, `129026` COG/SOG) and log sea-trial CSVs.
* Linux SocketCAN natively multicasts `can0` frames, allowing **OpenCPN** (chartplotter) and **DieselGodSuite** (engine diagnostics) to monitor the exact same NMEA 2000 bus simultaneously.

## Sea-Trial Workflow: OpenCPN Chartplotter + DieselGodSuite (`can0`)

Both **OpenCPN** and **DieselGodSuite Pro** can read the exact same `can0` NMEA 2000 interface simultaneously because Linux SocketCAN natively multicasts CAN frames to multiple listeners.

### 1. One-Tap Marine Startup
1. Connect your CANable 2.0 to the vessel's NMEA 2000 Micro-C backbone (**White = CAN_H**, **Blue = CAN_L**, **Black = GND**, **Red +12V = Disconnected**, **120Ω Terminator = OFF**).
2. In **DieselGodSuite**, tap **`⚓ Marine N2K`** on the top bar to automatically bring up `can0` at **250,000 bps** (`FD=false`) and start streaming live engine, fuel, depth, rudder, and GPS gauges.
3. Tap **`⏺ Record CSV`** on the **1. Live** tab to log timestamped sea-trial telemetry into `~/DieselGodSuite/logs/`.
4. Tap **`🗺 Chartplotter`** on the **1. Live** tab to launch **OpenCPN** alongside the diagnostic suite.

### 2. Configuring OpenCPN to Listen on `can0`
1. Inside **OpenCPN**, open **Options** (gear/wrench icon) → **Connections** → **Add Connection**.
2. Set **Type** to **CAN / SocketCAN (NMEA 2000)** and **Interface** to **`can0`**.
3. Keep **Input** checked and **Output** unchecked (passive listen-only mode prevents accidental bus writes during sea trials).
4. Click **Apply** and **OK** to overlay live vessel GPS (`PGN 129025/129026`) and water depth (`PGN 128267`) directly onto your NOAA ENC charts.

## 8. Inspection Cam & Visual Part / Pinout Scanner
- **Multi-Camera & USB Borescope Support:** Toggle between Rear 8MP (`/dev/video0`), Front 5MP (`/dev/video2`), and external USB borescopes (`/dev/video6`) with `0°/90°/180°/270°` rotation, `1.0x–4.0x` digital zoom, precision crosshair overlay, flash/screen-torch toggle, and automatic battery-saving pause when switching tabs.
- **Snapshots & Vision Identification:** Tap **SNAP PHOTO** to save timestamped JPEGs to `~/Pictures`, or tap **🔍 Identify Part & Pinout** to send the photo directly to the **4. AI Agent** tab for Gemini Vision OEM part-number OCR, Mitchell-style component location, wire colors, terminal pinouts, and multimeter test values.

## Medium-Duty Cab-Over Trucks & Offline Pinout Encyclopedia (`diag.db`)
- **Supported Makes:** Includes `med_duty_j1939.dbc` and offline `diag.db` entries (`seed_med_duty_trucks.py` & `seed_component_pinouts.py`) for **Hino** (J05E/J08E), **Isuzu** (4HK1/6HK1), **Mitsubishi Fuso** (4P10/Duonic), and **Nissan UD** (GH7/GH11), plus **GM 4L80E/4L60E/6.2L/6.5L/5.7L TBI** and **Marine ABYC/Volvo/MerCruiser** harnesses.
- **Offline PINOUTS Filter:** Tap **PINOUTS** in **2. Faults & DB** (or search by make/component) to view ASCII connector face diagrams, wire colors, component locations, and ohm/voltage test specs with zero internet access.
