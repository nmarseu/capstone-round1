"""Aggregate the synthetic + real data into dashboard/dashboard_data.csv (long format).

One row = one number / one bar on the Tableau dashboard. Columns:
chart, item, sort_order, value, unit, data_label, source
Run scripts/no_show_model.py first (it writes the risk scores used in chart 2).
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
a = pd.read_csv(ROOT / "data/synthetic/appointments.csv", parse_dates=["appointment_date"])
m = pd.read_csv(ROOT / "data/synthetic/inbound_messages.csv")
salons = pd.read_csv(ROOT / "data/synthetic/salons.csv")
risk = pd.read_csv(ROOT / "data/synthetic/no_show_risk_test.csv")
dogs = pd.read_csv(ROOT / "data/raw/berlin_registered_dogs.csv")
SYN = "synthetic (scripts/generate_synthetic_data.py)"
END = pd.Timestamp("2026-11-28")
rows = []


def add(chart, item, order, value, unit, label="synthetic", source=SYN):
    rows.append(dict(chart=chart, item=item, sort_order=order, value=float(value),
                     unit=unit, data_label=label, source=source))


lost = a.status.isin(["no_show", "late_cancel"])

# utilisation = booked grooming minutes / available groomer minutes (7.5 h per FTE per open day)
day = a.groupby(["salon_id", "appointment_date"]).duration_min.sum().reset_index().merge(
    salons[["salon_id", "groomers_fte"]])
day["util"] = day.duration_min / (day.groomers_fte * 7.5 * 60)
day["weekday"] = day.appointment_date.dt.day_name()

# lapsed = customers whose last completed visit was 12+ weeks ago
c = a[a.status == "completed"].groupby("customer_id").appointment_date.max()
lapsed = (END - c).dt.days > 84

# KPI tiles (the 6 numbers Chleo reads first)
add("kpi", "Revenue lost to no-shows + late cancellations / year", 1, a.lost_revenue_eur.sum(), "EUR")
add("kpi", "Booked slots lost", 2, 100 * lost.mean(), "%")
add("kpi", "Salon-days overbooked (demand turned away)", 3, 100 * (day.util > 1).mean(), "%")
add("kpi", "Salon-days under 70% busy (groomers idle)", 4, 100 * (day.util < 0.7).mean(), "%")
add("kpi", "Customers not back for 12+ weeks", 5, lapsed.sum(), "customers")
add("kpi", "Customer messages arriving when salons are closed", 6, 100 * (1 - m.within_opening_hours.mean()), "%")

# 1 lost revenue by salon (Module 1)
g = a.groupby("salon_id").lost_revenue_eur.sum().sort_values(ascending=False)
names = salons.set_index("salon_id").salon_name.str.replace("Fellwerk ", "")
for i, (sid, v) in enumerate(g.items(), 1):
    add("lost_revenue_by_salon", names[sid], i, v, "EUR")

# 2 the risk score works: no-show rate by predicted risk group (Module 1)
order = {"Low (50%)": 1, "Medium (30%)": 2, "High (20%)": 3}
for grp, v in risk.groupby("risk_group").apply(lambda d: 100 * (d.status == "no_show").mean()).items():
    add("no_show_by_risk_group", f"{grp.split(' ')[0]} risk", order[grp], v, "% no-show",
        "synthetic + model output", "scripts/no_show_model.py (test set Sep-Nov 2026)")

# 3 groomer utilisation by weekday (Module 3)
for i, wd in enumerate(["Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"], 1):
    add("utilisation_by_weekday", wd, i, 100 * day[day.weekday == wd].util.mean(), "% of groomer time booked")

# 4 messages by hour of day (Module 2)
for h, v in m.groupby(m.received_at.str[11:13].astype(int)).size().items():
    add("messages_by_hour", f"{h:02d}:00", h, v, "messages")

# 5 booking channel load (Module 2)
ch = {"phone": "Phone", "whatsapp": "WhatsApp", "instagram_dm": "Instagram DM",
      "website_form": "Web form", "email": "Email"}
for i, (k, v) in enumerate(m.channel.value_counts().items(), 1):
    add("messages_by_channel", ch[k], i, v, "messages / year")

# 6 real context: registered dogs in Berlin
for _, r in dogs.iterrows():
    add("berlin_dogs", str(r.year), int(r.year), r.registered_dogs_berlin, "dogs", "real", r.source)

out = pd.DataFrame(rows)
out["value"] = [round(v, 1) if u.startswith("%") else round(v) for v, u in zip(out.value, out.unit)]
out.to_csv(ROOT / "dashboard/dashboard_data.csv", index=False)

# extra numbers used in the docs
extra = {
    "appointments": len(a), "completed": int((a.status == "completed").sum()),
    "revenue": int(a.revenue_eur.sum()), "avg_ticket": round(a[a.status == "completed"].revenue_eur.mean(), 1),
    "no_show_pct": round(100 * (a.status == "no_show").mean(), 1),
    "late_cancel_pct": round(100 * (a.status == "late_cancel").mean(), 1),
    "util_overall": round(100 * day.util.mean(), 1), "customers": int(len(c)),
    "lapsed_pct": round(100 * lapsed.mean(), 1),
    "messages": len(m), "staff_hours": round(m.staff_handling_min.sum() / 60),
    "routine_pct": round(100 * m.category.isin(["booking_request", "price_question",
                                                 "availability_question", "reschedule_cancel"]).mean(), 1),
    "median_reply_h": round(pd.to_numeric(m.first_response_min, errors="coerce")[m.channel != "phone"].median() / 60, 2),
    "missed_calls": int(m.missed_call.sum()),
}
print(out.to_string()); print(extra)
