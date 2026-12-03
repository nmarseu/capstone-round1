"""Existing appointments for the demo week (1-5 Dec 2026), so the schedule looks like a real salon.

    python scripts/build_bookings.py

Writes data/synthetic/bookings.csv: one row per booked dog, per salon, day, time and groomer.
Rule: every groomer on the rota that day has a dog at every slot time (09:00 ... 16:30), EXCEPT the
slots that are still in free_slots.csv: there one groomer stays free (a groomer with the "large dogs"
skill when the free slot takes large dogs). So booked + free = the salon's real capacity, and a free
slot is always a gap in some groomer's day. Dogs and owners come from dogs.csv (same salon).
Everything is SYNTHETIC. The n8n branch "Load existing bookings (once)" copies this file into the
`bookings` tab; after that, new bookings from the landing page are added by the booking branch.
"""
from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SYN = ROOT / "data" / "synthetic"
rng = random.Random(21)

free = pd.read_csv(SYN / "free_slots.csv", dtype=str)
rota = pd.read_csv(SYN / "rota.csv", dtype={"employee_id": str})
dogs = pd.read_csv(SYN / "dogs.csv", dtype=str)
TIMES = ["09:00", "10:30", "12:00", "13:30", "15:00", "16:30"]
SERVICE = {"S": ["Full groom (bath + cut)", "Bath & brush", "Nail trim & paws", "Puppy intro"],
           "M": ["Full groom (bath + cut)", "Bath & brush", "De-shedding treatment"],
           "L": ["Full groom (bath + cut)", "De-shedding treatment", "Bath & brush"]}

rows = []
for (salon, date, weekday), _ in free.groupby(["salon_id", "date", "weekday"]):
    team = rota[(rota.salon_id == salon) & (rota.employee_id != "OPEN") & (rota[weekday] > 0)]
    pool = dogs[dogs.salon_id == salon].sample(frac=1, random_state=rng.randint(0, 10**6)).to_dict("records")
    for t in TIMES:
        gaps = free[(free.salon_id == salon) & (free.date == date) & (free.start == t)]
        busy = team.to_dict("records")
        for g in gaps.itertuples():  # leave one groomer free per free slot
            fit = [e for e in busy if (g.max_dog_size != "L") or "large dogs" in str(e["skills"])] or busy
            if fit:
                busy.remove(fit[-1])
        for e in busy:
            big_ok = "large dogs" in str(e["skills"])
            dog = next(d for d in pool if big_ok or d["dog_size"] != "L")
            pool.remove(dog)
            rows.append({
                "booking_id": f"{salon} {date} {t} {e['employee_id']}", "slot": f"{salon} {date} {t}",
                "salon_id": salon, "date": date, "weekday": weekday, "start": t,
                "groomer": e["name"], "groomer_id": e["employee_id"],
                "dog_name": dog["dog_name"], "breed": dog["breed"], "dog_size": dog["dog_size"],
                "service": rng.choice(SERVICE[dog["dog_size"]]), "customer": dog["owner_first_name"],
                "contact": "on file (" + dog["preferred_channel"] + ")",
                "status": "CONFIRMED", "booked_at": "", "message_id": "", "data_label": "synthetic (existing booking)"})

out = pd.DataFrame(rows).sort_values(["salon_id", "date", "start", "groomer"])
out.to_csv(SYN / "bookings.csv", index=False)
check = out.merge(free, left_on=["salon_id", "date", "start"], right_on=["salon_id", "date", "start"], how="inner")
print(f"wrote {len(out)} bookings for {out.salon_id.nunique()} salons; "
      f"{len(check)} share a time with a free slot (another groomer is free then), 0 double-booked groomers: "
      f"{not out.duplicated(['salon_id', 'date', 'start', 'groomer_id']).any()}")
