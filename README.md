# MPU6050 Static Characteristics Test Rig

Measuring the **static characteristics of an MPU6050 accelerometer used as a tilt sensor** (accuracy, sensitivity, offset, linearity, hysteresis, precision and drift) with an ESP32, a 28BYJ-48 stepper motor and a 3D-printed tilting bar.

*Sensors course project.*

![CAD model of the rig](images/cad_assembly.png)

## How it works

The MPU6050 is fixed on a bar. A 28BYJ-48 stepper motor tilts the bar to known angles, so the **motor angle is the true value**. At every angle the ESP32 reads the accelerometer and computes the tilt angle from gravity:

```
angle = atan2(a_y, a_z)        (averaged over 200 readings per point)
```

The commanded angle and the measured angle are printed as CSV. Python scripts then compute the static characteristics.

```
ESP32 ──► ULN2003 ──► 28BYJ-48 ──► bar with MPU6050
  ▲                                      │
  └──────────── I2C (SDA/SCL) ◄──────────┘
  │
  └── USB serial ──► log_serial.py ──► results.csv ──► analyze_*.py ──► plots + numbers
```

## Hardware

| Part | Notes |
|---|---|
| ESP32 dev board | |
| MPU6050 (GY-521 module) | right-angle header recommended |
| 28BYJ-48 stepper + ULN2003 driver board | 5 V |
| 3D-printed stand and bar | files in `cad/` |
| 2× M3 screw + nut | motor ears |
| 2× M3×6 screw | MPU6050 board |
| 1× M3×8 screw | set screw on the motor shaft |
| Jumper wires | flexible wires for the moving bar |

### Wiring

| From | To |
|---|---|
| ULN2003 IN1 / IN2 / IN3 / IN4 | ESP32 GPIO 19 / 18 / 5 / 17 |
| ULN2003 `+` / `-` | ESP32 5 V (VIN) / GND |
| MPU6050 VCC / GND | ESP32 3.3 V / GND |
| MPU6050 SDA / SCL | ESP32 GPIO 21 / 22 |

All grounds must be common. GPIO 5 is a boot-strapping pin: if upload fails with the driver connected, unplug IN3 during upload.

## Mechanical design

Parametric OpenSCAD model (`cad/mpu_tilt_rig.scad`) with ready-made STL and STEP files.

- **Stand:** backplate that holds the motor, base, gussets and an engraved angle scale (−60° to +60°) as an independent visual reference.
- **Bar:** D-shaped socket for the motor shaft with an M3 set screw, a pocket for the GY-521 board, and a pointer needle that reads the scale.

Print the stand upright with a brim and the bar flat, as exported (no supports needed). PLA, 0.2 mm layers, 20 % infill. Total about 90–100 g of filament.

To rebuild the STEP files: `pip install cadquery` then `python cad/make_step.py`.

## Software setup

**Firmware** (Arduino IDE)

1. Install ESP32 board support and the **AccelStepper** library.
2. Open `firmware/mpu6050_stepper_static_test/mpu6050_stepper_static_test.ino`, select *ESP32 Dev Module* and upload.
3. In the sketch, set `USE_AY` and `AXIS_SIGN` so the measured angle follows the motor in the right direction (see *Calibration* below).

**Python** (3.9 or newer)

```
pip install -r software/requirements.txt
```

## Running the test

Close the Arduino Serial Monitor first (only one program can use the port).

```
python software/log_serial.py COM4        # use your own port
```

| Command | What it does |
|---|---|
| `+` `-` / `]` `[` | jog the bar ±1° / ±5° |
| `z` | set the current motor position as 0° (bar must be level) |
| `c` | zero the MPU angle at the current position |
| `r` | read the MPU angle |
| `g 30` | go to 30° and print command and measurement |
| `s` | **accuracy test**: sweep −60°…+60° up and down, 3 cycles, saves `results.csv` |
| `d 600` | **precision / drift test**: hold the angle for 600 s, saves `drift.csv` |
| `x` | stop |

Then analyse:

```
python software/analyze_mpu_accuracy.py results.csv
python software/analyze_drift.py drift.csv
```

### Calibration of the axis

1. Level the bar, press `z`, then `c`, then `r` (should read about 0°).
2. Press `]` then `r`. The reading should be about **+5°**.
3. If it goes the other way set `AXIS_SIGN = -1.0`. If it barely changes set `USE_AY = true` (or `false`).

`firmware/mpu6050_zero_angle` is a separate MPU-only sketch that prints both candidate angles live, which is handy to find the right axis.

## Method: what is calculated

True value = motor angle. Error = measured − true. Full scale (FS) = largest minus smallest commanded angle.

| Characteristic | How it is calculated |
|---|---|
| Accuracy | maximum absolute error, also as % of FS; RMSE and mean absolute error |
| Sensitivity and offset | slope and intercept of the best-fit line `measured = S·true + b` |
| Linearity | maximum distance of the points from that line |
| Hysteresis | largest difference between the up and the down reading at the same angle |
| Repeatability | spread between cycles at the same angle and direction (needs ≥ 2 cycles) |
| Precision | standard deviation of readings at one fixed angle (`d` test) |
| Drift | slope of the angle vs. time at one fixed angle (`d` test) |

## Results

Data: `results/results.csv` — one up/down cycle, −30° to +30° in 5° steps (26 points).

![Accuracy and sensitivity](results/accuracy_sensitivity.png)
![All static characteristics](results/static_characteristics.png)

| Characteristic | Value |
|---|---|
| Sensitivity | 0.922 deg/deg (ideal 1) |
| Offset | −0.60° |
| R² of linear fit | 0.9987 |
| Maximum error | 3.34° (5.6 % of 60° FS) → accuracy 94.4 % FS |
| RMSE | 1.68° |
| Non-linearity | 1.01° (1.7 % FS) |
| Hysteresis | 1.92° max (3.2 % FS) |
| Precision, drift | test implemented (`d` command), results to be added |

### Discussion

- The response is very close to a straight line, but the sensitivity is about 8 % below 1, so the error grows with the angle.
- The hysteresis is consistent with the backlash of the 28BYJ-48 gearbox (about 1°), which means part of the measured error belongs to the **reference mechanism**, not to the MPU6050.
- Whether the missing 8 % comes from the motor/shaft coupling or from the sensor mounting still has to be checked against an independent angle reference (the engraved scale or a phone level).

## Limitations

- The motor angle is only a good reference if the stepper does not skip steps and the zero is set with the bar exactly level.
- The test measures the whole system (sensor, angle calculation, mounting), not the bare chip.
- One cycle and ±30° only so far: repeatability needs more cycles, and the full ±90° range is not yet covered.

## Repository structure

```
firmware/   ESP32 sketches (main test + MPU-only zero tool)
software/   serial logger and analysis / plotting scripts (Python)
cad/        OpenSCAD source, STL files for printing, STEP files for CAD
results/    measured data and plots
images/     pictures for this README
```

## License

MIT, see `LICENSE`.
