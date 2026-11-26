import glob
import re
import serial
import time


class ArduinoSerialReader:

  def __init__(self, port=None, baudrate=115200):
    # البحث التلقائي عن المنفذ إذا لم يُحدد
    if port is None:
      available_ports = glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*")
      if not available_ports:
        raise RuntimeError(
            "لم يتم العثور على أي منفذ Arduino! تأكدي من سلك الـ USB."
        )
      port = available_ports[0]

    print(f"Connecting to Arduino on {port}...")
    self.serial = serial.Serial(port=port, baudrate=baudrate, timeout=1)
    time.sleep(2)

    self.last_block = {}
    self.in_block = False

  def read_data(self):
    """قراءات الحساسات من السيريال من كود Arduino Mega.

    ملاحظة: هاي الدالة بترجع أقدم بلوك غير مقروء بالـ buffer. إذا البايثون
    تأخر بالقراءة (sleep أو حركة) ممكن ترجع قراءة قديمة. للقراءة الحديثة
    استخدمي read_fresh().
    """
    while True:
      raw = self.serial.readline()
      if not raw:
        return None

      line = raw.decode("utf-8", errors="replace").strip()

      if "SMART PLANT" in line:
        self.last_block = {}
        self.in_block = True
        continue

      if not self.in_block:
        continue

      if line.startswith("Raw Value:"):
        match = re.search(r":\s*(\d+)", line)
        if match:
          self.last_block["soil_raw"] = int(match.group(1))

      elif line.startswith("BME280 NOT DETECTED"):
        self.last_block["bme_connected"] = False

      elif line.startswith("Temperature:"):
        match = re.search(r":\s*(-?\d+(?:\.\d+)?)", line)
        if match:
          self.last_block["temperature"] = float(match.group(1))
          self.last_block["bme_connected"] = True

      elif line.startswith("Humidity:"):
        match = re.search(r":\s*(-?\d+(?:\.\d+)?)", line)
        if match:
          self.last_block["humidity"] = float(match.group(1))

      elif line.startswith("Pressure:"):
        match = re.search(r":\s*(-?\d+(?:\.\d+)?)", line)
        if match:
          self.last_block["pressure"] = float(match.group(1))

      elif line.startswith("Front:"):
        self.last_block["ldr_front"] = int(line.split(":")[1].strip())

      elif line.startswith("Back :") or line.startswith("Back:"):
        self.last_block["ldr_back"] = int(line.split(":")[1].strip())

      elif line.startswith("Left :") or line.startswith("Left:"):
        self.last_block["ldr_left"] = int(line.split(":")[1].strip())

      elif line.startswith("Right :") or line.startswith("Right:"):
        self.last_block["ldr_right"] = int(line.split(":")[1].strip())

      elif line and set(line) == {"="}:
        self.in_block = False
        required = (
            "soil_raw",
            "ldr_front",
            "ldr_back",
            "ldr_left",
            "ldr_right",
        )
        if all(k in self.last_block for k in required):
          return self.last_block.copy()

  def read_fresh(self, timeout=3.0):
    """يتجاهل أي بيانات قديمة متراكمة ويرجع أول بلوك جديد كامل.

    بيمسح الـ buffer ثم بينتظر البلوك الجاي من الأردوينو (حوالي
    REPORT_INTERVAL). بيرجع None إذا ما وصل بلوك خلال timeout ثانية.
    """
    if not (self.serial and self.serial.is_open):
      return None

    self.serial.reset_input_buffer()
    self.last_block = {}
    self.in_block = False

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
      data = self.read_data()
      if data:
        return data
    return None

  def send_command(self, command_char):
    """إرسال أحرف الحركة (F, B, R, L, S) للأردوينو"""
    if self.serial and self.serial.is_open:
      self.serial.write(command_char.encode("utf-8"))

  def close(self):
    """إغلاق اتصال السيريال بحماية"""
    if hasattr(self, "serial") and self.serial and self.serial.is_open:
      self.serial.close()