/*
  MPU6050 zero-angle tool (ESP32) - MPU ONLY, no motor.

  Wiring:  MPU6050 VCC -> 3.3V, GND -> GND, SDA -> GPIO21, SCL -> GPIO22

  What it does:
    Prints the tilt angle of the sensor 5 times per second, for BOTH
    possible axes, so you can see which one follows your bar:
        angle_X = atan2(ax, az)     (sensor tilting about its Y axis)
        angle_Y = atan2(ay, az)     (sensor tilting about its X axis)
    Tilt the board by hand: the angle that changes is the one to use in the
    main test (angle_X -> USE_AY = false, angle_Y -> USE_AY = true).

  Serial Monitor: 115200 baud, line ending "Newline".
    c   zero both angles at the current position (hold the board LEVEL first)
    u   undo the zero (back to raw angles)
*/

#include <Wire.h>

const int SDA_PIN = 21, SCL_PIN = 22;
const int MPU_ADDR = 0x68;
const int NUM_SAMPLES = 20;          // averaged per printed line (~100 ms)

float offsetX = 0, offsetY = 0;      // set by 'c'
float lastRawX = 0, lastRawY = 0;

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

// averaged raw angles in degrees; returns false if the sensor does not answer
bool readAngles(float &angX, float &angY) {
  double sx = 0, sy = 0, sz = 0; int n = 0;
  for (int i = 0; i < NUM_SAMPLES; i++) {
    float ax, ay, az;
    if (readAccel(ax, ay, az)) { sx += ax; sy += ay; sz += az; n++; }
    delay(5);
  }
  if (!n) return false;
  angX = atan2(sx / n, sz / n) * 180.0 / PI;
  angY = atan2(sy / n, sz / n) * 180.0 / PI;
  return true;
}

void setup() {
  Serial.begin(115200);
  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(400000);
  mpuWrite(0x6B, 0x00);   // wake up
  mpuWrite(0x1C, 0x00);   // +-2 g
  mpuWrite(0x1A, 0x03);   // low-pass ~44 Hz
  delay(100);
  Serial.println("Hold the board LEVEL and type 'c' to zero. 'u' = undo.");
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == 'c') {
      offsetX = lastRawX;
      offsetY = lastRawY;
      Serial.printf(">>> ZEROED (offsets: X %.2f, Y %.2f deg)\n", offsetX, offsetY);
    } else if (c == 'u') {
      offsetX = 0; offsetY = 0;
      Serial.println(">>> zero removed");
    }
  }

  float rx, ry;
  if (!readAngles(rx, ry)) {
    Serial.println("MPU6050 not responding - check SDA/SCL/VCC/GND");
    delay(500);
    return;
  }
  lastRawX = rx; lastRawY = ry;
  Serial.printf("angle_X = %7.2f deg    angle_Y = %7.2f deg\n", rx - offsetX, ry - offsetY);
  delay(100);
}
