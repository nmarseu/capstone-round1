"""Round 2 additions: the dog database (M1 rebooking reminders) and the employee database (M3 named rota).

    python scripts/build_dogs_and_staff.py

1. data/synthetic/dogs.csv       one row per dog (= per customer in appointments.csv, one dog each):
                                 name, owner, breed, salon, first/last visit, visits, last service,
                                 usual interval, favourite weekday, channel, reminder consent, next booking.
2. data/synthetic/employees.csv  fictional groomers per salon. Their working days add up to the salon's
                                 paid groomer days (FTE x 5), so the rota uses exactly the hours the
                                 staffing plan moves around.

Everything is SYNTHETIC (invented names). Own random seed, so the other synthetic files do not change.
"""
from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SYN = ROOT / "data" / "synthetic"
TODAY = pd.Timestamp("2026-11-28")  # last day of the booking history
rng = random.Random(11)

# ---------------------------------------------------------------- 1. dogs ----
DOG_NAMES = ["Bella", "Luna", "Balu", "Emma", "Paul", "Lotte", "Frieda", "Oskar", "Bruno", "Kalle", "Ida", "Nala",
             "Charly", "Rocky", "Mila", "Leo", "Lucy", "Amy", "Max", "Sammy", "Lilly", "Toni", "Kira", "Fiete",
             "Emil", "Ole", "Pepe", "Kiki", "Mats", "Juna", "Henry", "Polly", "Ronja", "Smilla", "Theo", "Hugo",
             "Maja", "Benny", "Coco", "Elli", "Filou", "Greta", "Jule", "Krümel", "Lasse", "Motte", "Nele", "Paula"]
OWNERS = ["Anna", "Jonas", "Lea", "Max", "Sophie", "Paul", "Marie", "Felix", "Emma", "Lukas", "Mia", "Ben", "Hannah",
          "Tom", "Laura", "Nina", "David", "Sarah", "Jan", "Julia", "Katrin", "Stefan", "Ayşe", "Mehmet", "Olga",
          "Chris", "Miriam", "Tobias", "Sandra", "Kai", "Lisa", "Moritz", "Elif", "Jana", "Niklas", "Vanessa"]
# usual weeks between grooms by coat (ESTIMATE from salon price lists / breed guides, see research/)
INTERVAL = {"curly": 5, "long": 6, "wire": 8, "double": 8, "short": 10}

a = pd.read_csv(SYN / "appointments.csv", parse_dates=["appointment_date"])
done = a[a.status == "completed"]
g = done.sort_values("appointment_date").groupby("customer_id")
dogs = pd.DataFrame({
    "salon_id": g.salon_id.agg(lambda s: s.mode().iloc[0]),
    "breed": g.breed.last(), "dog_size": g.dog_size.last(), "coat_type": g.coat_type.last(),
    "first_visit": g.appointment_date.min().dt.date, "last_visit": g.appointment_date.max().dt.date,
    "visits_12m": g.size(), "last_service": g.service.last(),
    "preferred_weekday": g.appointment_date.agg(lambda s: s.dt.strftime("%a").mode().iloc[0]),
    "preferred_channel": g.booking_channel.agg(lambda s: s.mode().iloc[0]),
}).reset_index()
dogs.insert(0, "dog_id", "D" + dogs.customer_id.str[1:])
dogs["dog_name"] = [rng.choice(DOG_NAMES) for _ in range(len(dogs))]
dogs["owner_first_name"] = [rng.choice(OWNERS) for _ in range(len(dogs))]
dogs["language"] = [rng.choice(["de"] * 6 + ["en"]) for _ in range(len(dogs))]
dogs["usual_interval_weeks"] = dogs.coat_type.map(INTERVAL).fillna(8).astype(int)
dogs["reminder_consent"] = [rng.random() < 0.85 for _ in range(len(dogs))]  # GDPR: only with consent
# about a third of recent customers already booked their next visit at the counter
last = pd.to_datetime(dogs.last_visit)
nxt = last + pd.to_timedelta(dogs.usual_interval_weeks * 7, unit="D")
booked = [(l > TODAY - pd.Timedelta(weeks=8)) and rng.random() < 0.35 for l in last]
dogs["next_booking"] = [n.date() if b and n > TODAY else "" for n, b in zip(nxt, booked)]
dogs["data_label"] = "synthetic (from appointments.csv)"
cols = ["dog_id", "customer_id", "dog_name", "owner_first_name", "language", "breed", "dog_size", "coat_type", "salon_id",
        "first_visit", "last_visit", "visits_12m", "last_service", "usual_interval_weeks", "preferred_weekday",
        "preferred_channel", "reminder_consent", "next_booking", "data_label"]
dogs = dogs[cols].sort_values("dog_id")
dogs.to_csv(SYN / "dogs.csv", index=False)

# ----------------------------------------------------------- 2. employees ----
FIRST = ["Lena", "Jonas", "Aylin", "Mehmet", "Sophie", "Tim", "Clara", "Deniz", "Marta", "Lukas", "Hanna", "Kemal",
         "Paula", "Nico", "Ewa", "Jule", "Sven", "Leyla", "Tobias", "Mira", "Fabian", "Ronja", "Ali", "Greta",
         "Malte", "Selin", "Anja", "Pit", "Nadia", "Ole", "Carla", "Yusuf", "Ines", "Bastian", "Zoe", "Emre"]
LAST = ["Krüger", "Schulz", "Yilmaz", "Becker", "Hoffmann", "Wagner", "Nowak", "Fischer", "Kaya", "Lange", "Wolf",
        "Braun", "Neumann", "Peters", "Demir", "Hartmann", "Koch", "Richter", "Jansen", "Vogel"]
DAYS = ["Tue", "Wed", "Thu", "Fri", "Sat"]
PATTERN = [5, 3, 4, 3, 5, 2, 4, 3]  # days per week: full-time 5, part-time 2-4
salons = pd.read_csv(SYN / "salons.csv")
names = rng.sample([f"{f} {l}" for f in FIRST for l in LAST], 200)
rows, k = [], 0
for s in salons.itertuples():
    total = round(s.groomers_fte * 5 + 0.01)  # paid groomer days per week (3.5 FTE -> 18)
    sizes, i = [], 0
    while sum(sizes) < total:
        sizes.append(min(PATTERN[i % len(PATTERN)], total - sum(sizes)))
        i += 1
    if sizes[-1] == 1:  # nobody works a single day: give it to the previous part-timer
        sizes.pop()
        sizes[[j for j, d in enumerate(sizes) if d < 5][-1]] += 1
    for j, days in enumerate(sizes):
        k += 1
        skills = []
        if j % 2 == 0 or days == 5:
            skills.append("large dogs")
        if j % 3 == 1:
            skills.append("hand stripping")
        if j % 3 == 2:
            skills.append("puppies & anxious dogs")
        rows.append({"employee_id": f"E{k:03d}", "name": names[k], "salon_id": s.salon_id,
                     "role": "senior groomer" if j == 0 else "groomer",
                     "days_per_week": days, "contract_hours": days * 7.5,
                     "skills": ", ".join(skills) or "all-round",
                     # full-timers have no fixed day off; part-timers name one day they never work
                     "never_works": "" if days >= 4 else rng.choice(DAYS),
                     "data_label": "synthetic (fictional names)"})
emp = pd.DataFrame(rows)
emp.to_csv(SYN / "employees.csv", index=False)
check = emp.groupby("salon_id").days_per_week.sum().to_frame("days").join(salons.set_index("salon_id").groomers_fte)
print(f"wrote {len(dogs)} dogs ({dogs.reminder_consent.mean():.0%} consent, {(dogs.next_booking != '').sum()} with a next booking)"
      f" and {len(emp)} employees")
print(check.T.to_string())
