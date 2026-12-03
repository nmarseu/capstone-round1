"""Round 2: the two small tables that let the booking assistant (M2) do part of M1 and M3's job.

1. data/synthetic/weekday_load.csv  (M3 staffing signal)
   % of groomer time booked per salon and weekday, from the 12 months of appointments.
   Same formula as the dashboard: booked grooming minutes / (groomer FTE x 7.5 h).
   The assistant offers flexible customers the quietest days first (usually Tue/Wed),
   so Saturday stays free for customers who can only come on Saturday.

2. data/synthetic/waitlist.csv  (M1 waitlist)
   Customers waiting for an earlier slot. When a cancellation frees a slot, the workflow
   picks the first matching person and drafts a "slot free" offer.

    python scripts/build_m3_inputs.py
"""
from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SYN = ROOT / "data" / "synthetic"

# ---- 1. weekday load per salon -------------------------------------------------------
a = pd.read_csv(SYN / "appointments.csv", parse_dates=["appointment_date"])
salons = pd.read_csv(SYN / "salons.csv")
day = a.groupby(["salon_id", "appointment_date"]).duration_min.sum().reset_index().merge(
    salons[["salon_id", "groomers_fte"]])
day["util"] = day.duration_min / (day.groomers_fte * 7.5 * 60)
day["weekday"] = day.appointment_date.dt.strftime("%a")
load = (day.groupby(["salon_id", "weekday"]).util.mean().mul(100).round(1)
        .rename("booked_pct").reset_index())
order = {"Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4, "Sat": 5}
load = load[load.weekday.isin(order)].sort_values(["salon_id", "weekday"], key=lambda s: s.map(order) if s.name == "weekday" else s)
load["data_label"] = "synthetic (from appointments.csv)"
load.to_csv(SYN / "weekday_load.csv", index=False)
print(load.groupby("weekday").booked_pct.mean().round(1).reindex(order).to_string())

# ---- 2. waitlist -----------------------------------------------------------------------
rng = random.Random(7)  # own seed, does not change the other synthetic files
FIRST = ["Anna", "Jonas", "Lea", "Max", "Sophie", "Paul", "Marie", "Felix", "Emma", "Lukas",
         "Mia", "Ben", "Hannah", "Tom", "Laura", "Nina", "David", "Sarah", "Jan", "Julia"]
DOGS = [("Bruno", "Cockapoo", "M"), ("Luna", "Maltese", "S"), ("Ole", "Australian Shepherd", "L"),
        ("Frieda", "Shih Tzu", "S"), ("Balu", "Golden Retriever", "L"), ("Kiki", "Yorkshire Terrier", "S"),
        ("Rocky", "Labradoodle", "M"), ("Lotte", "Pudel", "M"), ("Emil", "Border Terrier", "S"),
        ("Nala", "Samoyed", "L"), ("Pepe", "Havanese", "S"), ("Oskar", "Schnauzer", "M")]
DAYS = ["any", "any", "Tue", "Wed", "Thu", "Fri", "Sat", "Tue/Wed", "Fri/Sat"]
rows = []
for i, sid in enumerate(salons.salon_id.repeat(4), 1):
    name, breed, size = rng.choice(DOGS)
    rows.append({"salon_id": sid, "customer_first_name": rng.choice(FIRST),
                 "dog_name": name, "breed": breed, "dog_size": size, "preferred_days": rng.choice(DAYS),
                 "language": rng.choice(["de", "de", "de", "en"]),
                 "added_at": f"2026-11-{rng.randint(10, 29):02d}", "data_label": "synthetic"})
wl = pd.DataFrame(rows).sort_values(["salon_id", "added_at"]).reset_index(drop=True)
wl.insert(0, "waitlist_id", [f"W{i:03d}" for i in range(1, len(wl) + 1)])
wl.to_csv(SYN / "waitlist.csv", index=False)
print(f"wrote {len(load)} weekday-load rows and {len(wl)} waitlist rows")
