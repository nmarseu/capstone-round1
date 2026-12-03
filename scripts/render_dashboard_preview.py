"""Render dashboard/screenshots/dashboard_preview.png from the same data as the .twbx.
A static preview so the dashboard can be read on GitHub without Tableau."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "dashboard/dashboard_data.csv")
CORAL, TEAL, GREY, INK, MUTED = "#D9603F", "#00968A", "#8A96A3", "#1F2933", "#52606D"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#CBD2D9",
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK})

fig = plt.figure(figsize=(16, 18), dpi=150, facecolor="white")
# The Round 2 page (charts 1-9) sits in the top 75%, the staffing grids (10-11) below it.


def B(y):
    return 0.25 + 0.75 * y


def BH(h):
    return 0.75 * h


# Round 2: the Round 1 layout sits in the top 78% of the page, the POC row below it.
def Y(y):
    return B(0.215 + 0.785 * y)


def H(h):
    return BH(0.785 * h)

fig.text(0.02, Y(0.965), "Fellwerk: demand is growing, our capacity leaks away", fontsize=20, weight="bold", color=INK)
fig.text(0.02, Y(0.94), "10 salons, Dec 2025 – Nov 2026. Coral = the problem, teal = proof that the fix works.  "
         "M1 Fill every slot (1–2)  ·  M2 24/7 booking assistant (4–5, 7–8)  ·  M3 Smart staffing (3, 9–11)",
         fontsize=11, color=MUTED)

k = d[d.chart == "kpi"].sort_values("sort_order")
labels = ["lost to empty slots / year", "of booked slots lost", "salon-days overbooked",
          "salon-days under 70% busy", "customers not back in 12+ wks", "messages when salons closed"]
for i, ((_, r), lab) in enumerate(zip(k.iterrows(), labels)):
    x = 0.02 + i * 0.163
    v = {"EUR": "€{:,.0f}", "%": "{:.0f}%", "customers": "{:,.0f}"}[r.unit].format(r.value)
    fig.patches.append(plt.Rectangle((x, Y(0.80)), 0.152, H(0.11), transform=fig.transFigure,
                                     facecolor="#F5F7FA", edgecolor="none"))
    fig.text(x + 0.01, Y(0.855), v, fontsize=22, weight="bold", color=CORAL)
    fig.text(x + 0.01, Y(0.82), lab, fontsize=10, color=MUTED)


def style(ax, title):
    ax.set_title(title, loc="left", fontsize=12, weight="bold", color=INK)
    ax.spines[["top", "right"]].set_visible(False)


def hbar(ax, chart, color, title, fmtv="{:,.0f}"):
    s = d[d.chart == chart].sort_values("sort_order", ascending=False)
    ax.barh(s["item"], s["value"], color=color, height=0.6)
    for y, v in enumerate(s["value"]):
        ax.text(v, y, " " + fmtv.format(v), va="center", fontsize=9, color=INK)
    style(ax, title)
    ax.set_xticks([])
    ax.set_xlim(0, s["value"].max() * 1.3)


axs = [fig.add_axes([r[0], Y(r[1]), r[2], H(r[3])]) for r in ([0.12, 0.43, 0.20, 0.30], [0.44, 0.43, 0.20, 0.30], [0.72, 0.43, 0.26, 0.30],
                                 [0.05, 0.06, 0.30, 0.28], [0.44, 0.06, 0.20, 0.28], [0.72, 0.06, 0.26, 0.28])]
hbar(axs[0], "lost_revenue_by_salon", CORAL, "1. Empty slots cost €260k a year", "€{:,.0f}")
hbar(axs[1], "no_show_by_risk_group", TEAL, "2. The risk score finds the no-shows", "{:.1f}% no-show")

u = d[d.chart == "utilisation_by_weekday"].sort_values("sort_order")
axs[2].bar(u["item"].str[:3], u["value"], color=[CORAL if v >= 88 else GREY for v in u["value"]], width=0.6)
axs[2].axhline(100, color=MUTED, lw=1, ls="--")
axs[2].text(4.45, 101, "full", fontsize=8, color=MUTED, ha="right")
for x, v in enumerate(u["value"]):
    axs[2].text(x, v + 1.5, f"{v:.0f}%", ha="center", fontsize=9, color=INK)
axs[2].set_ylim(0, 112)
style(axs[2], "3. Saturdays overflow, Tuesdays sit idle")
axs[2].set_ylabel("% of groomer time booked")

h = d[d.chart == "messages_by_hour"].sort_values("sort_order")
axs[3].bar(h["item"].str[:2], h["value"], color=[GREY if 9 <= o < 18 else CORAL for o in h.sort_order], width=0.7)
style(axs[3], "4. Messages by hour: coral = salons closed (22%)")
axs[3].tick_params(axis="x", labelsize=8)
hbar(axs[4], "messages_by_channel", GREY, "5. Where customers write to us")

b = d[d.chart == "berlin_dogs"].sort_values("sort_order")
axs[5].plot(b["item"], b["value"], color=GREY, lw=2, marker="o", ms=6)
for x, v in zip(b["item"], b["value"]):
    axs[5].text(x, v + 1500, f"{v / 1000:.0f}k", ha="center", fontsize=9, color=INK)
axs[5].set_ylim(100000, 140000)
style(axs[5], "6. Registered dogs in Berlin (REAL data)")

# 7 POC checks + 8 cost and speed (Round 2 LangSmith test)
p = d[d.chart == "poc_checks"].sort_values("sort_order", ascending=False)
ax7 = fig.add_axes([0.2, B(0.035), 0.21, BH(0.135)])
ax7.barh(p["item"], p["value"], color=TEAL, height=0.6)
for y, v in enumerate(p["value"]):
    ax7.text(v, y, f" {v:.0f}%", va="center", fontsize=9, color=INK)
ax7.set_xlim(0, 115)
ax7.set_xticks([])
ax7.tick_params(axis="y", labelsize=9)
style(ax7, "7. POC passes its checks")
q = d[d.chart == "poc_kpi"].sort_values("sort_order")
fig.text(0.44, B(0.175), "8. POC: cost and speed per message", fontsize=12, weight="bold", color=INK)
for i, (_, r) in enumerate(q.iterrows()):
    x = 0.44 + i * 0.085
    fig.patches.append(plt.Rectangle((x, B(0.06)), 0.08, BH(0.09), transform=fig.transFigure, facecolor="#F5F7FA", edgecolor="none"))
    fig.text(x + 0.008, B(0.11), r.label.replace("EUR ", "€"), fontsize=18, weight="bold", color=TEAL)
    fig.text(x + 0.008, B(0.075), r["item"].replace(" (average)", "").replace(", hand-labelled", ""), fontsize=8.5, color=MUTED)

m3 = d[d.chart == "staffing_moves"].sort_values("sort_order")
ax9 = fig.add_axes([0.73, B(0.035), 0.25, BH(0.125)])
ax9.bar(m3["item"].str[:3], m3["value"], color=[TEAL if v > 0 else GREY for v in m3["value"]], width=0.6)
ax9.axhline(0, color=MUTED, lw=1)
for x, v in enumerate(m3["value"]):
    ax9.text(x, v + (1 if v >= 0 else -3), f"{v:+.0f} h", ha="center", fontsize=9, color=INK)
ax9.set_ylim(m3["value"].min() - 6, m3["value"].max() + 6)
ax9.set_yticks([])
style(ax9, "9. Staffing plan: move hours to busy days")

# 10 heatmap: busy % per salon and weekday, before / with the plan
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

hm = d[d.chart == "staffing_heatmap"]
salon_order = hm.groupby("item").sort_order.min().sort_values().index.tolist()
DAYS = ["Tue", "Wed", "Thu", "Fri", "Sat"]
cmap = LinearSegmentedColormap.from_list("busy", ["#F4F1EC", "#F2B8A6", CORAL])
fig.text(0.02, 0.228, "10. Busy % per salon and day: before vs with the staffing plan",
         fontsize=12, weight="bold", color=INK)
for k, phase in enumerate(["Before", "With plan"]):
    ax = fig.add_axes([0.12 + k * 0.215, 0.035, 0.2, 0.175])
    g = hm[hm.unit == phase].pivot(index="item", columns="series", values="value").reindex(index=salon_order, columns=DAYS)
    ax.imshow(g.values, cmap=cmap, vmin=50, vmax=110, aspect="auto")
    for (i, j), v in np.ndenumerate(g.values):
        ax.text(j, i, f"{v:.0f}%", ha="center", va="center", fontsize=8.5, color=INK if v < 95 else "white")
    ax.set_xticks(range(5), DAYS)
    ax.set_yticks(range(len(salon_order)), salon_order if k == 0 else [""] * len(salon_order))
    ax.tick_params(length=0, labelsize=9)
    ax.set_title(phase, fontsize=11, color=MUTED)
    for sp_ in ax.spines.values():
        sp_.set_visible(False)

# 11 rota by name for one salon
ro = d[d.chart == "rota"]
people = ro.groupby("item").sort_order.min().sort_values().index.tolist()
g = ro.pivot(index="item", columns="series", values="value").reindex(index=people, columns=DAYS)
ax11 = fig.add_axes([0.70, 0.035, 0.28, 0.175])
cmap2 = LinearSegmentedColormap.from_list("rota", ["#E3F1EF", TEAL])
ax11.imshow(np.ma.masked_invalid(g.values), cmap=cmap2, vmin=4, vmax=10, aspect="auto")
for (i, j), v in np.ndenumerate(g.values):
    ax11.text(j, i, "off" if np.isnan(v) else f"{v:g} h", ha="center", va="center", fontsize=8.5,
              color=MUTED if np.isnan(v) else "white" if v >= 8 else INK)
ax11.set_xticks(range(5), DAYS)
ax11.set_yticks(range(len(people)), people)
ax11.tick_params(length=0, labelsize=9)
for sp_ in ax11.spines.values():
    sp_.set_visible(False)
fig.text(0.60, 0.228, "11. Rota by name: Prenzlauer Berg, week of 7 Dec (suggestion)", fontsize=12, weight="bold", color=INK)

fig.text(0.02, 0.008, "Data: appointments, messages, revenue = SYNTHETIC (no real customer data); chart 2 = output of the "
         "no-show model; 7–8 = LangSmith test; 9–11 = staffing_plan.py (fictional staff). Berlin dogs = REAL. "
         "Sources: research/sector_research.md", fontsize=8.5, color=MUTED)
out = ROOT / "dashboard/screenshots/dashboard_preview.png"
out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out, facecolor="white")
print("wrote", out)
