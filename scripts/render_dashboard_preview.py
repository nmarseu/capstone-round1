"""Render dashboard/screenshots/dashboard_preview.png from the same data as the .twbx.
This is a static preview so the dashboard can be read on GitHub without Tableau."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "dashboard/dashboard_data.csv")
CORAL, TEAL, GREY, INK, MUTED = "#D9603F", "#00968A", "#8A96A3", "#1F2933", "#52606D"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#CBD2D9",
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK})

fig = plt.figure(figsize=(16, 10.5), dpi=150, facecolor="white")
fig.text(0.02, 0.965, "Fellwerk: where we lose time and money today", fontsize=20, weight="bold", color=INK)
fig.text(0.02, 0.94, "10 salons, Dec 2025 – Nov 2026. Coral = the problem, teal = what fixes it. "
         "Use case: AI sorts customer messages and drafts replies; staff approve every reply.", fontsize=11, color=MUTED)

k = d[d.chart == "kpi"].sort_values("sort_order")
fmt = {"messages": "{:,.0f}", "%": "{:.0f}%", "hours": "{:,.1f} h", "EUR": "€{:,.0f}"}
labels = ["customer messages / year", "are routine questions", "staff hours on messages / year",
          "median first reply (written)", "of booked slots lost", "lost to empty slots / year"]
for i, ((_, r), lab) in enumerate(zip(k.iterrows(), labels)):
    x = 0.02 + i * 0.163
    v = fmt[r.unit].format(r.value)
    if r.unit == "hours" and r.value > 100:
        v = "{:,.0f} h".format(r.value)
    fig.patches.append(plt.Rectangle((x, 0.80), 0.152, 0.11, transform=fig.transFigure,
                                     facecolor="#F5F7FA", edgecolor="none"))
    fig.text(x + 0.01, 0.855, v, fontsize=22, weight="bold", color=CORAL if i in (2, 3, 4, 5) else INK)
    fig.text(x + 0.01, 0.82, lab, fontsize=10, color=MUTED)

def hbar(ax, chart, color, title, fmtv="{:,.0f}"):
    s = d[d.chart == chart].sort_values("sort_order", ascending=False)
    ax.barh(s["item"], s["value"], color=color, height=0.6)
    for y, v in enumerate(s["value"]):
        ax.text(v, y, " " + fmtv.format(v), va="center", fontsize=9, color=INK)
    ax.set_title(title, loc="left", fontsize=12, weight="bold", color=INK)
    ax.spines[["top", "right"]].set_visible(False); ax.set_xticks([])
    ax.set_xlim(0, s["value"].max() * 1.25)

axs = [fig.add_axes(r) for r in ([0.12, 0.43, 0.20, 0.30], [0.40, 0.43, 0.25, 0.30], [0.80, 0.43, 0.17, 0.30],
                                 [0.12, 0.06, 0.20, 0.28], [0.48, 0.06, 0.17, 0.28], [0.72, 0.06, 0.25, 0.28])]
hbar(axs[0], "messages_by_type", CORAL, "1. Most messages are the same few questions")
h = d[d.chart == "messages_by_hour"].sort_values("sort_order")
axs[1].bar(h["item"].str[:2], h["value"], color=[GREY if 9 <= o < 18 else CORAL for o in h.sort_order], width=0.7)
axs[1].set_title("2. Messages by hour: coral = salon closed", loc="left", fontsize=12, weight="bold", color=INK)
axs[1].spines[["top", "right"]].set_visible(False); axs[1].tick_params(axis="x", labelsize=8)
hbar(axs[2], "reply_speed_conversion", TEAL, "3. Fast replies become bookings", "{:.0f}%")
hbar(axs[3], "lost_revenue_by_salon", CORAL, "4. Revenue lost to no-shows + late cancels", "€{:,.0f}")
hbar(axs[4], "reminder_effect", TEAL, "5. Reminders cut lost slots", "{:.1f}%")
b = d[d.chart == "berlin_dogs"].sort_values("sort_order")
axs[5].plot(b["item"], b["value"], color=GREY, lw=2, marker="o", ms=6)
for x, v in zip(b["item"], b["value"]):
    axs[5].text(x, v + 1500, f"{v/1000:.0f}k", ha="center", fontsize=9, color=INK)
axs[5].set_ylim(100000, 140000); axs[5].spines[["top", "right"]].set_visible(False)
axs[5].set_title("6. Registered dogs in Berlin (REAL data)", loc="left", fontsize=12, weight="bold", color=INK)
fig.text(0.02, 0.008, "Data: messages, appointments, revenue = SYNTHETIC (no real customer data). Berlin dogs = REAL "
         "(Berliner Finanzverwaltung via Berliner Kurier / Bund der Steuerzahler). Sources: research/sector_research.md",
         fontsize=8.5, color=MUTED)
out = ROOT / "dashboard/screenshots/dashboard_preview.png"
out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out, facecolor="white"); print("wrote", out)
