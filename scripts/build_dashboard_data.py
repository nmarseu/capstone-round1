"""Aggregate the synthetic + real data into dashboard/dashboard_data.csv (long format).

One row = one bar / one number on the Tableau dashboard. Columns:
chart, item, sort_order, value, unit, data_label, source
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
a = pd.read_csv(ROOT / "data/synthetic/appointments.csv")
m = pd.read_csv(ROOT / "data/synthetic/inbound_messages.csv")
salons = pd.read_csv(ROOT / "data/synthetic/salons.csv")
dogs = pd.read_csv(ROOT / "data/raw/berlin_registered_dogs.csv")
SYN = "synthetic (scripts/generate_synthetic_data.py)"
rows = []

def add(chart, item, order, value, unit, label="synthetic", source=SYN):
    rows.append(dict(chart=chart, item=item, sort_order=order, value=round(float(value), 3),
                     unit=unit, data_label=label, source=source))

lost = a.status.isin(["no_show", "late_cancel"])
resp = pd.to_numeric(m.first_response_min, errors="coerce")
written = m.channel != "phone"

# KPI tiles
add("kpi", "Customer messages per year", 1, len(m), "messages")
add("kpi", "Routine messages (booking, price, availability, reschedule)", 2,
    100 * m.category.isin(["booking_request", "price_question", "availability_question", "reschedule_cancel"]).mean(), "%")
add("kpi", "Staff hours spent on messages per year", 3, m.staff_handling_min.sum() / 60, "hours")
add("kpi", "Median first reply on WhatsApp/Instagram/email", 4, resp[written].median() / 60, "hours")
add("kpi", "Appointments lost to no-show or late cancellation", 5, 100 * lost.mean(), "%")
add("kpi", "Revenue lost to empty slots per year", 6, a.lost_revenue_eur.sum(), "EUR")

# 1 messages by category
names = {"booking_request": "Booking request", "price_question": "Price question",
         "reschedule_cancel": "Reschedule / cancel", "availability_question": "Free slot?",
         "breed_coat_question": "Breed / coat question", "complaint": "Complaint", "other": "Other"}
for i, (k, v) in enumerate(m.category.value_counts().items(), 1):
    add("messages_by_type", names[k], i, v, "messages")

# 2 messages by hour of day
for h, v in m.groupby(m.received_at.str[11:13].astype(int)).size().items():
    add("messages_by_hour", f"{h:02d}:00", h, v, "messages")

# 3 reply speed vs booking rate
fast = resp[written] <= 60
conv = m[written].groupby(fast).converted_to_booking.mean()
add("reply_speed_conversion", "Reply within 1 hour", 1, 100 * conv[True], "% become a booking")
add("reply_speed_conversion", "Reply after 1 hour+", 2, 100 * conv[False], "% become a booking")

# 4 lost revenue by salon
g = a.groupby("salon_id").agg(lost_eur=("lost_revenue_eur", "sum"))
g = g.join(salons.set_index("salon_id").salon_name).sort_values("lost_eur", ascending=False)
for i, (sid, r) in enumerate(g.iterrows(), 1):
    add("lost_revenue_by_salon", r.salon_name.replace("Fellwerk ", ""), i, r.lost_eur, "EUR")

# 5 reminder effect
rm = a[a.booking_channel != "walk_in"].groupby("reminder_sent").apply(
    lambda d: 100 * d.status.isin(["no_show", "late_cancel"]).mean())
add("reminder_effect", "No reminder sent", 1, rm[False], "% of slots lost")
add("reminder_effect", "Reminder sent", 2, rm[True], "% of slots lost")

# 6 real context: Berlin dogs
for _, r in dogs.iterrows():
    add("berlin_dogs", str(r.year), int(r.year), r.registered_dogs_berlin, "dogs", "real", r.source)

out = pd.DataFrame(rows)
(ROOT / "dashboard").mkdir(exist_ok=True)
out["value"] = [round(v, 1) if u.startswith("%") or u == "hours" else round(v) for v, u in zip(out.value, out.unit)]
out.to_csv(ROOT / "dashboard/dashboard_data.csv", index=False)
print(out.to_string())
