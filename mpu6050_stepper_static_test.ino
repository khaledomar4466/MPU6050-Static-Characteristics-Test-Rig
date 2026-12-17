/*
  MPU6050 static characteristics test with 28BYJ-48 + ULN2003 (ESP32)

  Wiring:
    ULN2003 IN1 -> GPIO19   IN2 -> GPIO18   IN3 -> GPIO5    IN4 -> GPIO17
    ULN2003 + / - -> 5V / GND (common ground with the ESP32)
    MPU6050 VCC -> 3.3V, GND -> GND, SDA -> GPIO21, SCL -> GPIO22

  Library: AccelStepper (Library Manager)

  Mounting: sensor axis ALONG the bar = X, sensor axis ALONG the motor shaft = Y.
  Tilt angle = atan2(ax, az). If your board is mounted the other way round,
  set USE_AY = true (uses ay instead of ax). If the sign is reversed, AXIS_SIGN = -1.

  Serial monitor (115200, "Newline"):
    + / -   jog +1 / -1 deg          ] / [   jog +5 / -5 deg
    z       set current position as 0 deg (do this when the bar is LEVEL)
    r       read the MPU angle now
    c       zero the MPU angle at the current position (bar must be level)
    u       undo the MPU zero (back to the raw reading)
    g <deg> go to angle, e.g. "g 30"
    s       start the automatic test, output = CSV
    d <sec> precision/drift test: hold the angle and record, e.g. "d 600"
    x       STOP the test / movement (position is kept)
*/

#include <Wire.h>
#include <AccelStepper.h>

// ---------- settings ----------
const int IN1 = 19, IN2 = 18, IN3 = 5, IN4 = 17;
const int SDA_PIN = 21, SCL_PIN = 22;
const int MPU_ADDR = 0x68;

// 28BYJ-48: 64:1 gearbox (really 63.68395:1) x 64 half-steps = 4075.77 per rev
const float STEPS_PER_REV = 4075.7728;
const float STEPS_PER_DEG = STEPS_PER_REV / 360.0;

const float MIN_ANGLE = -60, MAX_ANGLE = 60, STEP_ANGLE = 10;
const int   NUM_CYCLES = 3;
const int   SETTLE_MS = 1500;
const int   NUM_SAMPLES = 200;

const bool  USE_AY = true;
const float AXIS_SIGN = -1.0;
// -------------------------------

// ULN2003 needs the pin order IN1, IN3, IN2, IN4 with AccelStepper
AccelStepper stepper(AccelStepper::HALF4WIRE, IN1, IN3, IN2, IN4);

void mpuWrite(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(MPU_ADDR); Wire.write(reg); Wire.write(val); Wire.endTransmission();
}

bool readAccel(float &ax, float &ay, float &az) {
  Wire.beginTransmission(MPU_ADDR); Wire.write(0x3B); Wire.endTransmission(false);
  if (Wire.requestFrom(MPU_ADDR, 6) != 6) return false;
  int16_t x = (Wire.read() << 8) | Wire.read();
  int16_t y = (Wire.read() << 8) | Wire.read();
  int16_t z = (Wire.read() << 8) | Wire.read();
  ax = x / 16384.0; ay = y / 16384.0; az = z / 16384.0;
  return true;
}

float angleOffset = 0;          // set by the 'c' command (MPU zero)

// raw tilt angle from the accelerometer, averaged over NUM_SAMPLES readings
float rawAngle() {
  double s = 0, sz = 0; int n = 0;
  for (int i = 0; i < NUM_SAMPLES; i++) {
    float ax, ay, az;
    if (readAccel(ax, ay, az)) { s += USE_AY ? ay : ax; sz += az; n++; }
    delay(5);
  }
  if (!n) return NAN;
  return AXIS_SIGN * atan2(s / n, sz / n) * 180.0 / PI;
}

// angle after MPU zeroing
float measureAngle() { return rawAngle() - angleOffset; }

bool abortTest = false;        // set to true when you send 'x'

void checkAbort() {            // look for 'x' in the serial buffer
  while (Serial.available()) {
    if (Serial.read() == 'x') abortTest = true;
  }
}

void goToAngle(float deg) {
  stepper.moveTo(lround(deg * STEPS_PER_DEG));
  while (stepper.distanceToGo() != 0 && !abortTest) {
    stepper.run();
    checkAbort();
  }
  if (abortTest) stepper.moveTo(stepper.currentPosition());   // stop here, keep position
}

void waitMs(int ms) {          // delay that can be interrupted by 'x'
  for (int t = 0; t < ms && !abortTest; t += 50) { delay(50); checkAbort(); }
}

float currentAngle() { return stepper.currentPosition() / STEPS_PER_DEG; }

void point(int cycle, const char *dir, float cmd) {
  goToAngle(cmd);
  waitMs(SETTLE_MS);
  if (abortTest) return;
  float meas = measureAngle();
  Serial.printf("%d,%s,%.1f,%.2f,%.2f\n", cycle, dir, cmd, meas, meas - cmd);
}

// Hold the current angle and record the MPU for 'seconds' seconds.
// Each line = one reading averaged over NUM_SAMPLES (about 1 s).
// Used for PRECISION (scatter of the readings) and DRIFT (trend over time).
void driftTest(int seconds) {
  if (seconds <= 0) seconds = 300;
  Serial.println("time_s,angle_deg");
  unsigned long t0 = millis();
  while ((millis() - t0) / 1000.0 < seconds && !abortTest) {
    float a = measureAngle();
    checkAbort();
    if (abortTest) break;
    Serial.printf("%.1f,%.3f\n", (millis() - t0) / 1000.0, a);
  }
  Serial.println(abortTest ? "STOPPED" : "DONE_DRIFT");
}

void runTest() {
  Serial.println("cycle,direction,commanded_deg,measured_deg,error_deg");
  for (int c = 1; c <= NUM_CYCLES && !abortTest; c++) {
    // approach the first point from below so backlash is the same every cycle
    goToAngle(MIN_ANGLE - 5); waitMs(500);
    for (float a = MIN_ANGLE; a <= MAX_ANGLE + 0.01 && !abortTest; a += STEP_ANGLE) point(c, "up", a);
    for (float a = MAX_ANGLE; a >= MIN_ANGLE - 0.01 && !abortTest; a -= STEP_ANGLE) point(c, "down", a);
  }
  if (abortTest) { Serial.println("STOPPED"); return; }
  goToAngle(0);
  Serial.println("DONE");
}

void setup() {
  Serial.begin(115200);

  // ULN2003 input pins = ESP32 outputs
  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT);
  pinMode(IN4, OUTPUT);

  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(400000);
  mpuWrite(0x6B, 0x00);   // wake
  mpuWrite(0x1C, 0x00);   // +-2 g
  mpuWrite(0x1A, 0x03);   // low-pass ~44 Hz

  stepper.enableOutputs();         // make sure the library drives the 4 pins
  stepper.setMaxSpeed(700);        // steps/s (28BYJ-48 is slow; do not exceed ~900)
  stepper.setAcceleration(300);
  stepper.setCurrentPosition(0);

  Serial.println("Level the bar, press 'z' to zero. Commands: + - [ ] z c r g<deg> s x");
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  abortTest = false;
  switch (c) {
    case '+': goToAngle(currentAngle() + 1); break;
    case '-': goToAngle(currentAngle() - 1); break;
    case ']': goToAngle(currentAngle() + 5); break;
    case '[': goToAngle(currentAngle() - 5); break;
    case 'z': stepper.setCurrentPosition(0); Serial.println("zero set"); break;
    case 'r': Serial.printf("MPU angle: %.2f deg\n", measureAngle()); break;
    case 'g': { float d = Serial.parseFloat(); goToAngle(d);
                delay(SETTLE_MS);
                Serial.printf("cmd %.1f  meas %.2f\n", d, measureAngle()); break; }
    case 'c': {                        // zero the MPU at the current position
                angleOffset = 0;
                float a = rawAngle();
                if (a != a) { Serial.println("MPU not responding"); break; }
                angleOffset = a;
                Serial.printf("MPU zeroed (offset was %.2f deg)\n", a);
                break; }
    case 'u': angleOffset = 0; Serial.println("MPU zero removed"); break;
    case 's': runTest(); break;
    case 'd': { int sec = Serial.parseInt(); driftTest(sec); break; }   // e.g. "d 600" 
    case 'x': Serial.println("nothing is running"); break;
  }
}
