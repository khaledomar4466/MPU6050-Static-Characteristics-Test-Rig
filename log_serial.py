#!/usr/bin/env python3
"""
Serial logger for the MPU6050 + stepper test (runs on your COMPUTER).
    python log_serial.py COM3

Commands (type, then Enter):  + - ] [  z  c  r  g 30  s  d 600  x  q
  s        accuracy test      -> saves results.csv
  d 600    precision/drift test (hold the angle 600 s) -> saves drift.csv
  x        stop     q  quit
Close the Arduino Serial Monitor first (only one program can use the port).
"""
import sys, time, threading
import serial          # pip install pyserial

if len(sys.argv) < 2:
    print(__doc__); sys.exit(1)

ser = serial.Serial(sys.argv[1], 115200, timeout=0.2)
time.sleep(2)                       # ESP32 reboots when the port opens

mode = None                         # None, "test" or "drift"
rows = []
stop = False


def save(name, label):
    global mode
    with open(name, "w") as f:
        f.write("\n".join(rows) + "\n")
    print(f"\n>>> saved {len(rows) - 1} data rows to {name}")
    print(f">>> now run:  python {label} {name}")
    mode = None


def reader():
    global mode
    while not stop:
        raw = ser.readline()
        if not raw:
            continue
        line = raw.decode(errors="ignore").strip()
        if not line:
            continue
        print(line)
        if mode is None:
            continue
        if line == "STOPPED":
            mode = None
            print("\n>>> stopped, nothing saved.")
        elif mode == "test" and line == "DONE":
            save("results.csv", "analyze_mpu_accuracy.py")
        elif mode == "drift" and line == "DONE_DRIFT":
            save("drift.csv", "analyze_drift.py")
        elif mode == "test" and (line.startswith("cycle,") or line.count(",") == 4):
            rows.append(line)
        elif mode == "drift" and (line.startswith("time_s,") or (line.count(",") == 1 and line[0].isdigit())):
            rows.append(line)


threading.Thread(target=reader, daemon=True).start()
print("Commands: + - ] [ jog | z zero motor | c zero MPU | r read | g 30 go | s test | d 600 drift | x stop | q quit\n")

try:
    while True:
        cmd = input()
        if cmd.strip().lower() == "q":
            break
        if cmd.strip() == "s":
            rows.clear(); mode = "test"
        elif cmd.strip().startswith("d"):
            rows.clear(); mode = "drift"
        ser.write((cmd + "\n").encode())
finally:
    stop = True
    ser.close()
