#!/usr/bin/env python3
"""
Static characteristics of the MPU6050 angle measurement.

True value     = angle commanded to the stepper motor (commanded_deg)
Measured value = angle computed from the MPU6050     (measured_deg)

Usage:
    python analyze_mpu_accuracy.py results.csv

results.csv = the CSV lines printed by the ESP32 sketch (copy them from the
Serial Monitor and save). Header expected:
    cycle,direction,commanded_deg,measured_deg,error_deg
Other lines (like "DONE") are ignored.

Needs: numpy, pandas, matplotlib   ->   pip install numpy pandas matplotlib
"""
import sys
import io
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def load(path):
    keep = []
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if line.startswith("cycle,") or (line.count(",") == 4 and line[0].isdigit()):
                keep.append(line)
    df = pd.read_csv(io.StringIO("\n".join(keep)))
    df = df.dropna(subset=["commanded_deg", "measured_deg"]).copy()
    df["error"] = df["measured_deg"] - df["commanded_deg"]   # measured - true
    return df


def main(path):
    df = load(path)
    x = df["commanded_deg"].to_numpy()      # true
    y = df["measured_deg"].to_numpy()       # measured
    e = df["error"].to_numpy()
    fs = x.max() - x.min()                  # full-scale span (deg)

    # ---------- accuracy ----------
    mean_err = e.mean()                     # systematic error (bias)
    std_err = e.std(ddof=1)
    max_abs = np.abs(e).max()
    mae = np.abs(e).mean()
    rmse = np.sqrt((e ** 2).mean())
    acc_fs = 100 * (1 - max_abs / fs)

    # ---------- linear fit: measured = S * true + b ----------
    S, b = np.polyfit(x, y, 1)
    fit = S * x + b
    r2 = 1 - ((y - fit) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    nonlin = np.abs(y - fit).max()          # deg
    nonlin_pct = 100 * nonlin / fs

    # ---------- per-angle table ----------
    g = df.groupby(["direction", "commanded_deg"])["measured_deg"]
    tab = g.agg(["mean", "std", "min", "max"]).reset_index()
    tab["error"] = tab["mean"] - tab["commanded_deg"]

    # ---------- hysteresis (up vs down at the same commanded angle) ----------
    up = tab[tab.direction == "up"].set_index("commanded_deg")["mean"]
    dn = tab[tab.direction == "down"].set_index("commanded_deg")["mean"]
    hyst = (up - dn).dropna()
    hyst_max = hyst.abs().max() if len(hyst) else np.nan
    hyst_pct = 100 * hyst_max / fs if len(hyst) else np.nan

    # ---------- repeatability (spread between cycles, same angle & direction) ----------
    rep = (tab["max"] - tab["min"])
    rep_max = rep.max()
    rep_std = tab["std"].mean()
    rep_pct = 100 * rep_max / fs

    # ---------- print report ----------
    print("=" * 56)
    print(" MPU6050 angle measurement - static characteristics")
    print("=" * 56)
    print(f" points: {len(df)}   range: {x.min():.0f} to {x.max():.0f} deg  (FS = {fs:.0f} deg)")
    print("\n ACCURACY (true = motor angle)")
    print(f"   mean error (bias)      : {mean_err:+.3f} deg")
    print(f"   std of error           : {std_err:.3f} deg")
    print(f"   mean absolute error    : {mae:.3f} deg")
    print(f"   RMSE                   : {rmse:.3f} deg")
    print(f"   max |error|            : {max_abs:.3f} deg")
    print(f"   accuracy (1-max/FS)    : {acc_fs:.2f} % FS   (error = {100*max_abs/fs:.2f} % FS)")
    print("\n LINEAR FIT  measured = S * true + b")
    print(f"   sensitivity S          : {S:.4f}   (ideal 1)")
    print(f"   offset b               : {b:+.3f} deg   (ideal 0)")
    print(f"   R^2                    : {r2:.6f}")
    print(f"   non-linearity          : {nonlin:.3f} deg = {nonlin_pct:.2f} % FS")
    print("\n HYSTERESIS (up vs down)")
    print(f"   max                    : {hyst_max:.3f} deg = {hyst_pct:.2f} % FS")
    print("\n REPEATABILITY (between cycles)")
    print(f"   max spread             : {rep_max:.3f} deg = {rep_pct:.2f} % FS")
    print(f"   mean std               : {rep_std:.3f} deg")
    print("\n Per-angle table (mean over cycles)")
    print(tab.rename(columns={"commanded_deg": "true_deg", "mean": "meas_mean",
                              "std": "meas_std"}).round(3).to_string(index=False))

    out = path.rsplit(".", 1)[0]
    tab.to_csv(out + "_summary.csv", index=False)

    # ---------- plots ----------
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.8))

    ax[0].plot([x.min(), x.max()], [x.min(), x.max()], "k--", label="ideal")
    for d, c in (("up", "tab:blue"), ("down", "tab:red")):
        s = df[df.direction == d]
        ax[0].scatter(s.commanded_deg, s.measured_deg, s=18, c=c, alpha=.6, label=d)
    ax[0].plot(np.sort(x), S * np.sort(x) + b, "g-", lw=1, label=f"fit (S={S:.3f})")
    ax[0].set(xlabel="True angle (motor) [deg]", ylabel="Measured angle (MPU) [deg]",
              title="Input-output characteristic")
    ax[0].legend(); ax[0].grid(alpha=.3)

    for d, c in (("up", "tab:blue"), ("down", "tab:red")):
        s = df[df.direction == d]
        ax[1].scatter(s.commanded_deg, s.error, s=18, c=c, alpha=.6, label=d)
    ax[1].axhline(0, color="k", lw=.8)
    ax[1].set(xlabel="True angle [deg]", ylabel="Error = measured - true [deg]",
              title=f"Error  (max {max_abs:.2f} deg, RMSE {rmse:.2f} deg)")
    ax[1].legend(); ax[1].grid(alpha=.3)

    if len(hyst):
        ax[2].bar(hyst.index, hyst.values, width=(fs / max(len(hyst), 1)) * .6)
    ax[2].axhline(0, color="k", lw=.8)
    ax[2].set(xlabel="True angle [deg]", ylabel="up - down [deg]",
              title=f"Hysteresis (max {hyst_max:.2f} deg)")
    ax[2].grid(alpha=.3)

    plt.tight_layout()
    plt.savefig(out + "_plots.png", dpi=150)
    print(f"\n saved: {out}_summary.csv, {out}_plots.png")
    plt.show()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1])
