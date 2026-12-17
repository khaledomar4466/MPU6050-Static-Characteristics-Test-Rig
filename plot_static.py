import sys
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "results/results.csv")
df["err"] = df.measured_deg - df.commanded_deg
x, y, e = df.commanded_deg.values, df.measured_deg.values, df.err.values
FS = x.max() - x.min()

S, b = np.polyfit(x, y, 1)
fit = S*x + b
res = y - fit
r2 = 1 - (res**2).sum()/((y - y.mean())**2).sum()
up = df[df.direction == "up"].set_index("commanded_deg")
dn = df[df.direction == "down"].set_index("commanded_deg")
hyst = (up.measured_deg - dn.measured_deg).dropna()
Su, bu = np.polyfit(up.index, up.measured_deg, 1)
Sd, bd = np.polyfit(dn.index, dn.measured_deg, 1)

m = dict(
 n=len(df), FS=FS, bias=e.mean(), std=e.std(ddof=1), maxabs=np.abs(e).max(),
 rmse=np.sqrt((e**2).mean()), S=S, b=b, r2=r2, nl=np.abs(res).max(),
 hmax=hyst.abs().max(), hang=hyst.abs().idxmax(), Su=Su, Sd=Sd, bu=bu, bd=bd)
for k, v in m.items(): print(f"{k:7s} {v:.4f}" if isinstance(v, float) else f"{k:7s} {v}")
print("hysteresis per angle:\n", hyst.round(2).to_string())

plt.rcParams.update({"font.size": 10})
fig, ax = plt.subplots(2, 2, figsize=(13, 9.5))
cu, cd = "tab:blue", "tab:red"

a = ax[0, 0]
a.plot([x.min(), x.max()], [x.min(), x.max()], "k--", lw=1, label="Ideal (slope 1)")
a.plot(up.index, up.measured_deg, "o-", c=cu, ms=5, lw=1, label="Up sweep")
a.plot(dn.index, dn.measured_deg, "s-", c=cd, ms=5, lw=1, label="Down sweep")
xs = np.array([x.min(), x.max()])
a.plot(xs, S*xs + b, "g-", lw=1.5, label=f"Best-fit line: y = {S:.3f}x {b:+.2f}")
a.set(xlabel="True angle - motor [deg]", ylabel="Measured angle - MPU6050 [deg]",
      title="1. Input-output characteristic (sensitivity, offset)")
a.legend(loc="upper left"); a.grid(alpha=.3)
a.text(.97, .05, f"Sensitivity S = {S:.3f}\nOffset b = {b:+.2f} deg\nR² = {r2:.5f}",
       transform=a.transAxes, ha="right", va="bottom",
       bbox=dict(boxstyle="round", fc="white", ec="gray"))

a = ax[0, 1]
a.axhline(0, c="k", lw=.8)
a.plot(up.index, up.err, "o-", c=cu, ms=5, lw=1, label="Up sweep")
a.plot(dn.index, dn.err, "s-", c=cd, ms=5, lw=1, label="Down sweep")
a.axhline(e.mean(), c="gray", ls=":", label=f"Mean error {e.mean():+.2f} deg")
a.set(xlabel="True angle [deg]", ylabel="Error = measured - true [deg]",
      title=f"2. Accuracy: error vs angle (max |e| = {np.abs(e).max():.2f} deg)")
a.legend(); a.grid(alpha=.3)

a = ax[1, 0]
a.axhline(0, c="k", lw=.8)
a.bar(hyst.index, hyst.values, width=3.2, color="tab:purple", alpha=.8)
a.set(xlabel="True angle [deg]", ylabel="Up reading - Down reading [deg]",
      title=f"3. Hysteresis (max {hyst.abs().max():.2f} deg = {100*hyst.abs().max()/FS:.1f} % FS)")
a.grid(alpha=.3)

a = ax[1, 1]
a.axhline(0, c="k", lw=.8)
ru = up.measured_deg - (S*up.index + b); rd = dn.measured_deg - (S*dn.index + b)
a.plot(up.index, ru, "o-", c=cu, ms=5, lw=1, label="Up sweep")
a.plot(dn.index, rd, "s-", c=cd, ms=5, lw=1, label="Down sweep")
a.set(xlabel="True angle [deg]", ylabel="Deviation from best-fit line [deg]",
      title=f"4. Non-linearity (max {np.abs(res).max():.2f} deg = {100*np.abs(res).max()/FS:.1f} % FS)")
a.legend(); a.grid(alpha=.3)

fig.suptitle(f"MPU6050 static characteristics  (true = stepper angle, {len(df)} points, "
             f"range {x.min():.0f} to {x.max():.0f} deg, 1 cycle)", fontsize=13)
plt.tight_layout(rect=[0, 0, 1, .96])
plt.savefig("results/static_characteristics.png", dpi=150)
