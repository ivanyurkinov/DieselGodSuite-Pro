import fcntl
import struct
import array

def set_custom_baud(fd, baud=8192):
    """Forces Linux termios2 BOTHER custom baud rate (essential for CH340 at 8192 baud)."""
    TCGETS2 = 0x802C542A
    TCSETS2 = 0x402C542B
    BOTHER = 0o010000
    CBAUD = 0o010017
    buf = array.array('I', [0] * 11)
    fcntl.ioctl(fd, TCGETS2, buf)
    buf[2] &= ~CBAUD
    buf[2] |= BOTHER
    buf[9] = baud   # c_ispeed
    buf[10] = baud  # c_ospeed
    fcntl.ioctl(fd, TCSETS2, buf)

import serial
import time

# Common GM OBD-I / Standalone 4L80E TCM Fault Codes
GM_4L80E_CODES = {
    12: ("Diagnostic Mode Active", "Normal flash confirmation (no distributor reference pulse on gas ECMs)."),
    13: ("Oxygen Sensor / Open Circuit", "Gas ECMs only; ignore on mechanical diesel."),
    15: ("Trans Fluid Temp (TFT) Sensor Low", "High resistance / open circuit in internal TFT sensor."),
    16: ("System Voltage Out of Range", "Battery/ignition voltage below 9V or above 16V at TCM."),
    21: ("Throttle Position Sensor (TPS) High", "Pump-mounted TPS signal voltage too high (>4.8V) or open ground."),
    22: ("Throttle Position Sensor (TPS) Low", "Pump-mounted TPS signal voltage too low (<0.2V) or shorted to ground."),
    24: ("Output Vehicle Speed Sensor (VSS) Loss", "No signal from rear tailhousing VSS or DRAC module."),
    28: ("Transmission Fluid Pressure (TFP) Switch Fault", "Invalid gear state combination from internal pressure manifold."),
    37: ("Brake Switch Stuck On", "TCC brake release circuit stuck open/active."),
    38: ("Brake Switch Stuck Off", "No brake pedal input detected during deceleration cycles."),
    39: ("Torque Converter Clutch (TCC) Slip", "Excessive RPM difference between input and output speed in lockup."),
    51: ("PROM / Mem-Cal Calibration Error", "Faulty or improperly seated calibration chip inside TCM."),
    52: ("System Voltage High Long", "Sustained over-voltage condition at TCM."),
    53: ("System Voltage High", "Charging system spike above 17.5V."),
    58: ("Trans Fluid Temp (TFT) Sensor High", "Short to ground in internal TFT sensor or extreme overheat."),
    68: ("Transmission Component Slipping", "Measured gear ratio does not match commanded gear."),
    69: ("TCC Stuck On", "Converter clutch remains applied when commanded off."),
    72: ("VSS Signal Loss / Intermittent", "Erratic output shaft speed signal from tailhousing sensor."),
    73: ("Force Motor (PCS) Current Error", "Line pressure control solenoid circuit open, shorted, or out of spec."),
    74: ("Input Speed Sensor (ISS) Fault", "No signal from front turbine speed sensor."),
    75: ("System Voltage Low", "Low battery/alternator voltage affecting solenoid operation."),
    79: ("Transmission Fluid Overtemp", "TFT exceeded safe operating threshold (>265°F / 130°C)."),
    81: ("Shift Solenoid B (2-3) Circuit Fault", "Open or short in 2-3 shift solenoid or TCM driver."),
    82: ("Shift Solenoid A (1-2) Circuit Fault", "Open or short in 1-2 shift solenoid or TCM driver."),
    83: ("TCC PWM Solenoid Circuit Fault", "Open or short in torque converter clutch solenoid circuit."),
    85: ("Undefined Ratio / Gear Error", "Transmission ratio out of expected range for commanded gear."),
    86: ("Low Ratio / Mechanical Slip", "Calculated ratio lower than commanded gear."),
    87: ("High Ratio / Mechanical Slip", "Calculated ratio higher than commanded gear."),
}


class GMALDLClient:
    """8192-Baud GM OBD-I ALDL Serial Interface for Standalone 4L80E TCM & ECMs."""

    def __init__(self, port="/dev/diag_kline", baudrate=8192, timeout=0.4):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser = None

    def connect(self):
        self.ser = serial.Serial(
            port=self.port,
            baudrate=9600,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=self.timeout,
        )
        set_custom_baud(self.ser.fileno(), self.baudrate)
        return True

    def disconnect(self):
        if self.ser and self.ser.is_open:
            self.ser.close()

    @staticmethod
    def calc_checksum(packet_bytes):
        return (256 - (sum(packet_bytes) & 0xFF)) & 0xFF

    def request_mode(self, device_id=0xF2, mode=0x01, msg_id=0x00):
        """
        Sends an ALDL Mode request:
        [Device ID, Length (0x56 + payload_bytes), Mode, (optional Msg ID), Checksum]
        """
        if not self.ser or not self.ser.is_open:
            raise RuntimeError("ALDL serial port is not open.")

        if mode == 0x01:
            payload = [device_id, 0x57, mode, msg_id]
        else:
            payload = [device_id, 0x56, mode]

        frame = bytes(payload + [self.calc_checksum(payload)])
        self.ser.reset_input_buffer()
        self.ser.write(frame)
        time.sleep(0.08)
        return self.ser.read(128)

    def probe_nodes(self):
        """Scans standard GM ALDL node IDs (0xF2/0xF3 4L80E TCM, 0xF4 ECM, 0xF1/0xF9 ABS)."""
        found = []
        candidates = {
            0xF2: "4L80E Standalone TCM (Primary)",
            0xF3: "4L80E Standalone TCM (Alt)",
            0xF4: "Engine Control Module (ECM/PCM)",
            0xF1: "ABS / Brake Controller",
            0xF9: "ABS / Body Module",
        }
        for node_id, label in candidates.items():
            resp = self.request_mode(device_id=node_id, mode=0x01, msg_id=0x00)
            if len(resp) > 4:
                found.append((node_id, label, resp.hex(" ")))
        return found

    @staticmethod
    def decode_4l80e_stream(raw_bytes):
        """
        Decodes common 1991-1995 Standalone 4L80E Mode 1 Message 0 payload offsets.
        Strips echoed request if single-wire Rx/Tx adapter is used.
        """
        if not raw_bytes or len(raw_bytes) < 12:
            return None

        # Locate response header (0xF2 or 0xF3 followed by length byte >= 0x58)
        start = -1
        for i in range(len(raw_bytes) - 3):
            if raw_bytes[i] in (0xF2, 0xF3) and raw_bytes[i + 1] > 0x58:
                start = i
                break

        if start == -1 or len(raw_bytes) < start + 14:
            return {"raw_hex": raw_bytes.hex(" "), "note": "Unrecognized or partial ALDL frame"}

        d = raw_bytes[start + 3 :]  # Data bytes after [ID, Len, Mode]
        if len(d) < 12:
            return {"raw_hex": raw_bytes.hex(" "), "note": "Short data payload"}

        tps_volts = round((d[2] / 255.0) * 5.0, 2)
        tps_pct = round((d[2] / 255.0) * 100.0, 1)
        tft_c = d[3] - 40
        tft_f = round((tft_c * 9 / 5) + 32, 1)
        vss_mph = d[4]
        iss_rpm = int.from_bytes(d[5:7], "big")
        oss_rpm = int.from_bytes(d[7:9], "big")
        gear_map = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th (OD)", 0: "Park/Neutral/Rev"}
        cmd_gear = gear_map.get(d[9] & 0x07, f"Raw({d[9]})")
        tcc_locked = bool(d[10] & 0x01)

        return {
            "tps_volts": tps_volts,
            "tps_pct": tps_pct,
            "trans_temp_f": tft_f,
            "vss_mph": vss_mph,
            "input_rpm": iss_rpm,
            "output_rpm": oss_rpm,
            "commanded_gear": cmd_gear,
            "tcc_locked": tcc_locked,
            "raw_hex": raw_bytes[start:].hex(" "),
        }

    @staticmethod
    def decode_57_4l60e_stream(raw_bytes):
        """Decodes 1994-1995 GM 5.7L TBI + 4L60E ($0D mask, Node 0xF4) Mode 1 Msg 0."""
        if not raw_bytes or len(raw_bytes) < 20:
            return None
        start = next((i for i in range(len(raw_bytes) - 3) if raw_bytes[i] == 0xF4 and raw_bytes[i + 1] > 0x60), -1)
        if start == -1 or len(raw_bytes) < start + 22:
            return {"raw_hex": raw_bytes.hex(" "), "note": "Partial 0xF4 PCM frame"}
        d = raw_bytes[start + 3 :]
        return {
            "coolant_f": round(((d[4] * 0.75 - 40) * 9 / 5) + 32, 1),
            "tps_volts": round((d[6] / 255.0) * 5.0, 2),
            "rpm": d[8] * 25,
            "vss_mph": d[10],
            "map_kpa": round((d[12] * 0.369) + 10.3, 1),
            "o2_mv": round(d[14] * 4.44, 0),
            "trans_temp_f": round(((d[18] - 40) * 9 / 5) + 32, 1),
            "raw_hex": raw_bytes[start:].hex(" "),
        }
