/*
  Leafy robot - Arduino Mega firmware
  بروتوكول: USB Serial 115200، سطر JSON لكل رسالة.
  يرسل كل ثانية:  {"type":"sensors", ...}
  يستقبل أوامر نصية: WATER | LIGHT_SEEK | STOP | RESUME | PING
  يرد: {"type":"ack","cmd":"WATER","ok":true,"detail":"pumped_3s"}
  أحداث: {"type":"event","name":"light_seek_done","detail":"..."}

  حمايات على مستوى الفيرموير:
   - المضخة ممنوعة إذا water_ok=0، وحد أقصى 3 ثواني، وcooldown بين عمليتين.
   - STOP يوقف المضخة والموتورات فوراً ويبقى "مقفل" لين RESUME.
   - Watchdog: إذا ما وصل أي سطر (PING) من الراسبيري 15 ثانية -> توقف كل شي.

  المكتبات: Adafruit BME280 + Adafruit Unified Sensor
  عدّل الدبابيس حسب توصيلك.
*/
#include <Wire.h>
#include <Adafruit_BME280.h>

// ---------- الدبابيس (عدّلها) ----------
const uint8_t LDR_FL = A0, LDR_FR = A1, LDR_BL = A2, LDR_BR = A3;
const uint8_t SOIL_PIN = A4;
const uint8_t WATER_LEVEL_PIN = 22;      // حساس مستوى الماء الرقمي
const int     WATER_OK_LEVEL = HIGH;     // HIGH = في ماء (اعكسها إذا حساسك معكوس)
const uint8_t PUMP_PIN = 30;
const bool    PUMP_ACTIVE_HIGH = true;   // الريليه: false إذا بيشتغل على LOW
const int     CLIFF_PIN = -1;            // -1 = غير موجود. HIGH = حافة
const int     BATT_PIN = -1;             // -1 = لا يوجد حساس بطارية -> يُرسل null
const float   BATT_DIVIDER = 3.0;        // نسبة مقسم الجهد (Vbat = Vpin * DIVIDER)

// ---------- الحدود ----------
const unsigned long PUMP_MAX_MS = 3000;
const unsigned long PUMP_COOLDOWN_MS = 10000;
const unsigned long WATCHDOG_MS = 15000;
const unsigned long SEEK_MAX_MS = 30000;
const int SEEK_TARGET_RAW = 250;         // "مضيء كفاية": أقل raw = أسطع. يتوقف عند هالمستوى (مش أقوى مصدر!)

Adafruit_BME280 bme;
bool bmeOk = false;

bool pumpOn = false, stopped = false, seeking = false;
unsigned long pumpOffAt = 0, pumpEndedAt = 0, lastRx = 0, lastSend = 0, seekStart = 0;
String line;

// ---------- الموتورات: عبّي هاي الدوال حسب الـ motor driver ----------
void stopMotors()   { /* TODO: اطفي كل الموتورات */ }
void driveForward() { /* TODO */ }
void turnLeft()     { /* TODO */ }
void turnRight()    { /* TODO */ }

// ---------- أدوات ----------
bool waterOk() { return digitalRead(WATER_LEVEL_PIN) == WATER_OK_LEVEL; }

void pumpSet(bool on) {
  pumpOn = on;
  digitalWrite(PUMP_PIN, (on == PUMP_ACTIVE_HIGH) ? HIGH : LOW);
}

void ack(const char* cmd, bool ok, const char* detail) {
  Serial.print(F("{\"type\":\"ack\",\"cmd\":\""));
  Serial.print(cmd);
  Serial.print(F("\",\"ok\":"));
  Serial.print(ok ? F("true") : F("false"));
  Serial.print(F(",\"detail\":\""));
  Serial.print(detail);
  Serial.println(F("\"}"));
}

void event(const char* name, const char* detail) {
  Serial.print(F("{\"type\":\"event\",\"name\":\""));
  Serial.print(name);
  Serial.print(F("\",\"detail\":\""));
  Serial.print(detail);
  Serial.println(F("\"}"));
}

void printNum(const char* key, float v, int dec) {
  Serial.print(F(",\""));
  Serial.print(key);
  Serial.print(F("\":"));
  if (isnan(v)) Serial.print(F("null")); else Serial.print(v, dec);
}

int avgRaw(uint8_t a, uint8_t b) { return (analogRead(a) + analogRead(b)) / 2; }

void sendSensors() {
  float t = NAN, h = NAN, p = NAN;
  if (bmeOk) { t = bme.readTemperature(); h = bme.readHumidity(); p = bme.readPressure() / 100.0F; }
  Serial.print(F("{\"type\":\"sensors\",\"ldr_fl\":")); Serial.print(analogRead(LDR_FL));
  Serial.print(F(",\"ldr_fr\":")); Serial.print(analogRead(LDR_FR));
  Serial.print(F(",\"ldr_bl\":")); Serial.print(analogRead(LDR_BL));
  Serial.print(F(",\"ldr_br\":")); Serial.print(analogRead(LDR_BR));
  Serial.print(F(",\"soil_raw\":")); Serial.print(analogRead(SOIL_PIN));
  printNum("temperature", t, 1); printNum("humidity", h, 1); printNum("pressure", p, 1);
  Serial.print(F(",\"water_ok\":")); Serial.print(waterOk() ? 1 : 0);
  if (BATT_PIN >= 0) printNum("battery_v", analogRead(BATT_PIN) * (5.0 / 1023.0) * BATT_DIVIDER, 2);
  else Serial.print(F(",\"battery_v\":null"));
  // المسافات: أضف قراءات VL53L0X هنا إذا بدك. null = غير متوفر
  Serial.print(F(",\"dist\":null"));
  if (CLIFF_PIN >= 0) { Serial.print(F(",\"cliff\":")); Serial.print(digitalRead(CLIFF_PIN) == HIGH ? 1 : 0); }
  else Serial.print(F(",\"cliff\":null"));
  Serial.print(F(",\"pump\":")); Serial.print(pumpOn ? 1 : 0);
  Serial.println(F("}"));
}

void emergencyHalt() {
  pumpSet(false);
  stopMotors();
  seeking = false;
}

// ---------- الأوامر ----------
void startSeek() {
  seeking = true;
  seekStart = millis();
}

void seekTick() {
  if (!seeking) return;
  if (millis() - seekStart > SEEK_MAX_MS) { stopMotors(); seeking = false; event("light_seek_done", "timeout"); return; }
  if (CLIFF_PIN >= 0 && digitalRead(CLIFF_PIN) == HIGH) { stopMotors(); seeking = false; event("light_seek_done", "cliff_stop"); return; }
  int front = avgRaw(LDR_FL, LDR_FR), back = avgRaw(LDR_BL, LDR_BR);
  int left = avgRaw(LDR_FL, LDR_BL), right = avgRaw(LDR_FR, LDR_BR);
  // الهدف: ضوء ساطع غير مباشر، مش أقوى مصدر. إذا الأمام مضيء كفاية -> وقّف.
  if (front <= SEEK_TARGET_RAW) { stopMotors(); seeking = false; event("light_seek_done", "target_reached"); return; }
  // أقل raw = أسطع (دائرتك: إذا معكوسة اعكس المقارنات)
  if (back < front && back < left && back < right) turnLeft();       // خلفي أسطع -> لُفّ
  else if (left < right && left < front) turnLeft();
  else if (right < left && right < front) turnRight();
  else driveForward();
}

void handleCommand(String c) {
  c.trim();
  lastRx = millis();
  if (c == "PING") return;
  if (c == "STOP") { emergencyHalt(); stopped = true; ack("STOP", true, "stopped"); return; }
  if (c == "RESUME") { stopped = false; ack("RESUME", true, "resumed"); return; }
  if (c == "WATER") {
    if (stopped) { ack("WATER", false, "stopped"); return; }
    if (!waterOk()) { ack("WATER", false, "tank_empty"); return; }
    if (pumpOn) { ack("WATER", false, "pump_busy"); return; }
    if (pumpEndedAt != 0 && millis() - pumpEndedAt < PUMP_COOLDOWN_MS) { ack("WATER", false, "cooldown"); return; }
    pumpSet(true);
    pumpOffAt = millis() + PUMP_MAX_MS;
    ack("WATER", true, "pumped_3s");
    return;
  }
  if (c == "LIGHT_SEEK") {
    if (stopped) { ack("LIGHT_SEEK", false, "stopped"); return; }
    startSeek();
    ack("LIGHT_SEEK", true, "started");
    return;
  }
  ack(c.c_str(), false, "unknown_cmd");
}

void setup() {
  Serial.begin(115200);
  pinMode(PUMP_PIN, OUTPUT);
  pumpSet(false);                      // المضخة مطفية من أول لحظة
  pinMode(WATER_LEVEL_PIN, INPUT_PULLUP);
  if (CLIFF_PIN >= 0) pinMode(CLIFF_PIN, INPUT);
  bmeOk = bme.begin(0x76) || bme.begin(0x77);
  lastRx = millis();
}

void loop() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n') { handleCommand(line); line = ""; }
    else if (line.length() < 40) line += ch;
    else line = "";
  }
  // حماية المضخة
  if (pumpOn && (millis() >= pumpOffAt || !waterOk() || stopped)) {
    pumpSet(false);
    pumpEndedAt = millis();
  }
  // watchdog: انقطع الراسبيري -> توقف كل شي
  if (millis() - lastRx > WATCHDOG_MS && (pumpOn || seeking)) {
    emergencyHalt();
    event("watchdog_halt", "no_pi_heartbeat");
  }
  seekTick();
  if (millis() - lastSend >= 1000) { lastSend = millis(); sendSensors(); }
}