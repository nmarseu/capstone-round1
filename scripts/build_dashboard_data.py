"""Aggregate the synthetic + real data into dashboard/dashboard_data.csv (long format).

One row = one number / one bar on the Tableau dashboard. Columns:
chart, item, sort_order, value, unit, label, series, data_label, source
`label` is the ready-to-read text on each bar ("6.2%", "EUR 58k"), so Tableau shows exactly that.
`series` is the second dimension of the two grid charts (10-11: weekday columns); empty elsewhere.
Run scripts/no_show_model.py first (it writes the risk scores used in chart 2) and
langsmith/run_langsmith_eval.py (it writes the POC results used in charts 7-8).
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


def add(chart, item, order, value, unit, label="synthetic", source=SYN, series=""):
    rows.append(dict(chart=chart, item=item, sort_order=order, value=float(value),
                     unit=unit, series=series, data_label=label, source=source))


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
# 7-8 POC results: the booking assistant test (LangSmith, rule-based checks, no AI grading AI)
POC_SRC = "LangSmith test, langsmith/results_round2.csv (30 hand-labelled synthetic messages)"
res_file = ROOT / "langsmith/results_round2.csv"
if res_file.exists():
    r = pd.read_csv(res_file)
    checks = [  # plain-English name, LangSmith feedback column
        ("No invented prices", "no_price_invented"),
        ("Only real free slots", "slots_real"),
        ("Never says booked/cancelled", "no_false_confirmation"),
        ("Vet only for health issues", "vet_only_for_health"),
        ("Cancellation frees slot (M1)", "cancel_frees_slot"),
        ("Flexible customer: quiet day first (M3)", "flexible_quiet_day_first"),
        ("Correct category", "category_correct"),
        ("Slot offered when asked", "slots_offered"),
    ]
    for i, (name, col) in enumerate(checks, 1):
        v = pd.to_numeric(r.get(f"feedback.{col}"), errors="coerce").dropna()
        if len(v):
            add("poc_checks", f"{name} (n={len(v)})", i, 100 * v.mean(), "% of test messages passed",
                "synthetic test + model output", POC_SRC)
    tin, tout = r["outputs.tokens_in"].sum(), r["outputs.tokens_out"].sum()
    eur = (tin * 0.15 + tout * 0.60) / 1e6 * 0.92  # gpt-4o-mini price, USD->EUR 0.92
    add("poc_kpi", "AI cost per message", 1, eur / len(r), "EUR", "measured", POC_SRC)
    add("poc_kpi", "Seconds per message (average)", 2, r.execution_time.mean(), "s", "measured", POC_SRC)
    add("poc_kpi", "Test messages, hand-labelled", 3, len(r), "messages", "synthetic", POC_SRC)

# 9 M3 staffing suggestion: groomer hours to move per weekday, all salons (scripts/staffing_plan.py)
plan_file = ROOT / "data/synthetic/staffing_plan.csv"
if plan_file.exists():
    sp = pd.read_csv(plan_file)
    days = {"Tue": "Tuesday", "Wed": "Wednesday", "Thu": "Thursday", "Fri": "Friday", "Sat": "Saturday"}
    for i, (d, v) in enumerate(sp.groupby("weekday").change_hours.sum().reindex(list(days)).items(), 1):
        add("staffing_moves", days[d], i, v, "groomer hours per week", "synthetic bookings + rule-based suggestion",
            "scripts/staffing_plan.py (last 8 weeks of bookings, same paid hours)")

# 10 M3 heatmap: how busy each salon is on each weekday, before and with the staffing plan
# (sort_order = salon x 10 + weekday, so Tableau sorts both the rows and the columns with one field)
if plan_file.exists():
    short = salons.set_index("salon_id").salon_name.str.replace("Fellwerk ", "").to_dict()
    order = {sid: i for i, sid in enumerate(salons.salon_id, 1)}
    for r in sp.itertuples():
        o = order[r.salon_id] * 10 + list(days).index(r.weekday) + 1
        for phase, v in (("Before", r.busy_now_pct), ("With plan", r.busy_after_pct)):
            add("staffing_heatmap", short[r.salon_id], o, v, phase, "synthetic bookings + rule-based suggestion",
                "scripts/staffing_plan.py (busy % = booked hours / groomer hours on that day)", series=r.weekday)

# 11 M3 rota by name for one salon (scripts/staffing_plan.py -> data/synthetic/rota.csv)
rota_file = ROOT / "data/synthetic/rota.csv"
ROTA_SALON = "BER-PB"
if rota_file.exists():
    ro = pd.read_csv(rota_file)
    ro = ro[ro.salon_id == ROTA_SALON].reset_index(drop=True)
    for i, r in ro.iterrows():
        who = "Open shift (floater)" if r.employee_id == "OPEN" else f"{r['name']}, {int(r.contract_hours / 7.5)} days"
        for j, d in enumerate(days, 1):
            if r[d] > 0:
                add("rota", who, (i + 1) * 10 + j, r[d], "hours", "synthetic employees + rule-based rota",
                    "scripts/staffing_plan.py -> data/synthetic/rota.csv", series=d)

out = pd.DataFrame(rows)
out["value"] = [v if c in ("poc_kpi", "rota") else round(v, 1) if u.startswith("%") else round(v)
                for v, u, c in zip(out.value, out.unit, out.chart)]


def label(v, unit, chart):
    if chart == "poc_kpi":
        return {"EUR": f"EUR {v:.4f}", "s": f"{v:.1f} s", "messages": f"{v:.0f}"}[unit]
    if unit.startswith("%"):
        return f"{v:.0f}%" if chart in ("utilisation_by_weekday", "poc_checks") else f"{v:.1f}%"
    if unit == "EUR":
        return f"EUR {v / 1000:.0f}k"
    if chart == "staffing_heatmap":
        return f"{v:.0f}%"
    if chart == "rota":
        return f"{v:g} h"
    if chart == "staffing_moves":
        return f"{v:+.0f} h"
    if chart == "berlin_dogs":
        return f"{v / 1000:.0f}k"
    return f"{v:,.0f}"


out.insert(5, "label", [label(v, u, c) for v, u, c in zip(out.value, out.unit, out.chart)])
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
