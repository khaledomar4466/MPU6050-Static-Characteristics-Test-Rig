#!/usr/bin/env python3
"""
Precision and drift of the MPU6050 angle at ONE fixed angle.

    python analyze_drift.py drift.csv

drift.csv comes from the sketch command  "d 600"  (hold the angle, record 10 min).
Columns: time_s,angle_deg
"""
import sys, io
import numpy as np, pandas as pd
import matplotlib.pyplot as plt

path = sys.argv[1] if len(sys.argv) > 1 else "drift.csv"
keep = [l.strip() for l in open(path, errors="ignore")
        if l.startswith("time_s,") or (l.count(",") == 1 and l.strip()[:1].isdigit())]
df = pd.read_csv(io.StringIO("\n".join(keep)))
t, a = df.time_s.to_numpy(), df.angle_deg.to_numpy()
T = t.max() - t.min()

mean, std = a.mean(), a.std(ddof=1)
p2p = a.max() - a.min()

slope, icpt = np.polyfit(t, a, 1)              # deg per second
trend = slope * t + icpt
noise = (a - trend).std(ddof=1)                # scatter after removing the drift
drift_total = slope * T
drift_min, drift_hour = slope * 60, slope * 3600

print("=" * 52)
print(" PRECISION and DRIFT  (one fixed angle)")
print("=" * 52)
print(f" readings: {len(a)}   duration: {T/60:.1f} min   mean angle: {mean:.3f} deg")
print("\n PRECISION (scatter of the readings)")
print(f"   standard deviation (1 sigma) : {std:.4f} deg")
print(f"   +-3 sigma band               : +-{3*std:.4f} deg")
print(f"   peak-to-peak                 : {p2p:.4f} deg")
print(f"   noise after removing drift   : {noise:.4f} deg")
print("\n DRIFT (trend over time)")
print(f"   drift rate                   : {drift_min:+.5f} deg/min  ({drift_hour:+.4f} deg/hour)")
print(f"   total change over the test   : {drift_total:+.4f} deg")

fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), gridspec_kw={"width_ratios": [2.2, 1]})
ax[0].plot(t / 60, a, ".", ms=4, c="tab:blue", label="readings")
ax[0].plot(t / 60, trend, "r-", lw=2, label=f"trend: {drift_min:+.4f} deg/min")
ax[0].set(xlabel="Time [min]", ylabel="Measured angle [deg]", title="Drift: angle vs time at a fixed position")
ax[0].legend(); ax[0].grid(alpha=.3)
ax[1].hist(a, bins=min(30, max(8, len(a) // 8)), color="tab:green", alpha=.8)
ax[1].axvline(mean, c="k", ls="--")
ax[1].set(xlabel="Measured angle [deg]", ylabel="Count", title=f"Precision: sigma = {std:.4f} deg")
ax[1].grid(alpha=.3)
plt.tight_layout()
out = path.rsplit(".", 1)[0] + "_plots.png"
plt.savefig(out, dpi=150)
print(f"\n saved {out}")
plt.show()
