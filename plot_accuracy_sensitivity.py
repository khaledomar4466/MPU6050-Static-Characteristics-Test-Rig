import sys
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "results/results.csv")
df["err"] = df.measured_deg - df.commanded_deg
x, y, e = df.commanded_deg.values, df.measured_deg.values, df.err.values
FS = x.max() - x.min()
S, b = np.polyfit(x, y, 1)
up, dn = df[df.direction == "up"], df[df.direction == "down"]
Su = np.polyfit(up.commanded_deg, up.measured_deg, 1)[0]
Sd = np.polyfit(dn.commanded_deg, dn.measured_deg, 1)[0]
mae, rmse, mx = np.abs(e).mean(), np.sqrt((e**2).mean()), np.abs(e).max()
print(f"FS={FS:.0f}  max|e|={mx:.2f} ({100*mx/FS:.2f}% FS)  accuracy={100-100*mx/FS:.2f}% FS")
print(f"MAE={mae:.2f}  RMSE={rmse:.2f}  mean error={e.mean():+.2f}")
print(f"S={S:.4f} (up {Su:.4f}, down {Sd:.4f})  offset={b:+.2f}")

fig, ax = plt.subplots(1, 2, figsize=(13, 5.2))
a = ax[0]
a.plot([x.min(), x.max()], [x.min(), x.max()], "k--", lw=1, label="Ideal (S = 1)")
a.plot(up.commanded_deg, up.measured_deg, "o", c="tab:blue", label="Up sweep")
a.plot(dn.commanded_deg, dn.measured_deg, "s", c="tab:red", label="Down sweep")
xs = np.array([x.min(), x.max()])
a.plot(xs, S*xs + b, "g-", lw=1.8, label=f"Best fit: y = {S:.3f}x {b:+.2f}")
a.set(xlabel="True angle - motor [deg]", ylabel="Measured angle - MPU6050 [deg]", title="Sensitivity")
a.legend(loc="upper left"); a.grid(alpha=.3)
a.text(.97, .05, f"Sensitivity = {S:.3f} deg/deg\n(up {Su:.3f}, down {Sd:.3f})\nOffset = {b:+.2f} deg",
       transform=a.transAxes, ha="right", va="bottom", bbox=dict(boxstyle="round", fc="white", ec="gray"))

a = ax[1]
a.axhline(0, c="k", lw=.8)
a.plot(up.commanded_deg, up.err, "o-", c="tab:blue", lw=1, label="Up sweep")
a.plot(dn.commanded_deg, dn.err, "s-", c="tab:red", lw=1, label="Down sweep")
a.axhline(mx, c="gray", ls=":"); a.axhline(-mx, c="gray", ls=":", label=f"Max |error| = {mx:.2f} deg")
a.set(xlabel="True angle [deg]", ylabel="Error = measured - true [deg]", title="Accuracy")
a.legend(loc="upper right"); a.grid(alpha=.3)
a.text(.03, .05, f"Accuracy = {100-100*mx/FS:.1f} % FS\n(max error {100*mx/FS:.1f} % of {FS:.0f} deg)\nRMSE = {rmse:.2f} deg\nMean abs error = {mae:.2f} deg",
       transform=a.transAxes, ha="left", va="bottom", bbox=dict(boxstyle="round", fc="white", ec="gray"))
plt.tight_layout()
plt.savefig("results/accuracy_sensitivity.png", dpi=150)
