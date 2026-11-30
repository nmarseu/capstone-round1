"""Generate the SYNTHETIC datasets for the Fellwerk Grooming capstone.

Everything this script writes is synthetic (invented). The parameters (prices,
no-show rates, channel mix, handling time) are ESTIMATES anchored on the public
sources listed in research/sector_research.md. Re-run with:

    python scripts/generate_synthetic_data.py

The random seed is fixed, so the output is reproducible.
"""

from __future__ import annotations

import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

SEED = 42
OUT = Path(__file__).resolve().parents[1] / "data" / "synthetic"
START = date(2025, 12, 1)
END = date(2026, 11, 28)  # 12 months of history up to the submission week

random.seed(SEED)

# ---------------------------------------------------------------- salons ----
SALONS = [
    # id, name, city, district, opened, tables, groomers_fte, demand factor
    ("BER-PB", "Fellwerk Prenzlauer Berg", "Berlin", "Pankow", 2019, 4, 4.0, 1.15),
    ("BER-FH", "Fellwerk Friedrichshain", "Berlin", "Friedrichshain-Kreuzberg", 2020, 3, 3.0, 1.05),
    ("BER-KB", "Fellwerk Kreuzberg", "Berlin", "Friedrichshain-Kreuzberg", 2021, 3, 3.0, 1.00),
    ("BER-CH", "Fellwerk Charlottenburg", "Berlin", "Charlottenburg-Wilmersdorf", 2021, 4, 3.5, 1.10),
    ("BER-ST", "Fellwerk Steglitz", "Berlin", "Steglitz-Zehlendorf", 2022, 3, 3.0, 0.95),
    ("POT-01", "Fellwerk Potsdam", "Potsdam", "Babelsberg", 2023, 2, 2.0, 0.85),
    ("HAM-01", "Fellwerk Hamburg Eimsbuettel", "Hamburg", "Eimsbuettel", 2023, 3, 3.0, 1.00),
    ("LEI-01", "Fellwerk Leipzig", "Leipzig", "Suedvorstadt", 2024, 2, 2.0, 0.80),
    ("MUC-01", "Fellwerk Muenchen Schwabing", "Muenchen", "Schwabing", 2024, 3, 2.5, 1.05),
    ("CGN-01", "Fellwerk Koeln Ehrenfeld", "Koeln", "Ehrenfeld", 2025, 2, 2.0, 0.85),
]

# ---------------------------------------------------------- price list -----
# price_eur and duration_min per dog size. ESTIMATE based on published
# price lists of Berlin salons (see sector_research.md).
SERVICES = {
    "Full groom (bath + cut)": {"S": (65, 90), "M": (85, 120), "L": (110, 150)},
    "Bath & brush": {"S": (45, 60), "M": (55, 75), "L": (70, 90)},
    "Hand stripping": {"S": (80, 105), "M": (100, 135), "L": (125, 165)},
    "De-shedding treatment": {"S": (50, 60), "M": (65, 75), "L": (80, 95)},
    "Puppy intro": {"S": (40, 45), "M": (40, 45), "L": (45, 50)},
    "Nail trim & paws": {"S": (15, 15), "M": (15, 15), "L": (18, 20)},
}
SERVICE_MIX = [0.42, 0.22, 0.10, 0.10, 0.06, 0.10]

BREEDS = [
    # breed, size, coat
    ("Mixed breed", "M", "short"), ("Mixed breed", "S", "long"),
    ("Labrador Retriever", "L", "double"), ("Golden Retriever", "L", "double"),
    ("French Bulldog", "S", "short"), ("Dachshund (wire-haired)", "S", "wire"),
    ("Cockapoo / Doodle", "M", "curly"), ("Miniature Poodle", "S", "curly"),
    ("Shih Tzu", "S", "long"), ("Maltese", "S", "long"), ("Yorkshire Terrier", "S", "long"),
    ("Border Terrier", "S", "wire"), ("Schnauzer (miniature)", "S", "wire"),
    ("Australian Shepherd", "M", "double"), ("Bernese Mountain Dog", "L", "double"),
    ("Havanese", "S", "long"), ("Jack Russell Terrier", "S", "short"),
    ("Goldendoodle", "L", "curly"), ("Chihuahua", "S", "short"), ("Samoyed", "L", "double"),
]
BREED_W = [14, 8, 7, 6, 5, 5, 9, 6, 6, 4, 4, 3, 4, 4, 2, 4, 3, 5, 3, 2]

CHANNELS = ["phone", "whatsapp", "instagram_dm", "email", "website_form", "walk_in"]
CHANNEL_W = [0.34, 0.27, 0.12, 0.08, 0.14, 0.05]
# ESTIMATE: no-show multiplier per channel (DM bookings are less committed)
CHANNEL_NOSHOW = {"phone": 0.9, "whatsapp": 1.0, "instagram_dm": 1.5, "email": 1.0,
                  "website_form": 1.1, "walk_in": 0.3}

SEASON = {1: 0.80, 2: 0.82, 3: 0.95, 4: 1.05, 5: 1.12, 6: 1.15, 7: 1.10,
          8: 1.00, 9: 1.00, 10: 0.97, 11: 0.92, 12: 1.08}
WEEKDAY = {0: 0.0, 1: 1.0, 2: 1.0, 3: 1.05, 4: 1.15, 5: 1.25, 6: 0.0}  # Mon/Sun closed


def daterange(a: date, b: date):
    d = a
    while d <= b:
        yield d
        d += timedelta(days=1)


def write(name: str, rows: list[dict]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {name}: {len(rows):,} rows")


def main() -> None:
    write("salons.csv", [
        {"salon_id": s[0], "salon_name": s[1], "city": s[2], "district": s[3],
         "opened_year": s[4], "grooming_tables": s[5], "groomers_fte": s[6],
         "data_label": "synthetic"} for s in SALONS])

    write("price_list.csv", [
        {"service": svc, "dog_size": size, "price_eur": p, "duration_min": d,
         "data_label": "estimate"}
        for svc, sizes in SERVICES.items() for size, (p, d) in sizes.items()])

    # ------------------------------------------------- customers + appts ---
    customers: dict[str, list[dict]] = {s[0]: [] for s in SALONS}
    cust_counter = 0
    appts, enquiries = [], []
    appt_id = enq_id = 0

    for day in daterange(START, END):
        wd = WEEKDAY[day.weekday()]
        if wd == 0 or (day.month == 12 and day.day in (24, 25, 26, 31)) or (day.month == 1 and day.day == 1):
            continue
        for sid, _n, city, _d, opened, tables, fte, demand in SALONS:
            # capacity: ~4.3 dogs per groomer FTE per open day (ESTIMATE)
            booked = max(0, int(random.gauss(fte * 4.3 * demand * SEASON[day.month] * wd, 1.6)))
            for _ in range(booked):
                pool = customers[sid]
                new = not pool or random.random() < 0.24
                if new:
                    cust_counter += 1
                    breed, size, coat = random.choices(BREEDS, BREED_W)[0]
                    cust = {"customer_id": f"C{cust_counter:05d}", "breed": breed,
                            "size": size, "coat": coat, "visits": 0,
                            # ESTIMATE: some owners are habitually unreliable
                            "flaky": min(4.0, random.lognormvariate(-0.15, 0.65)), "no_shows": 0}
                    pool.append(cust)
                else:
                    cust = random.choice(pool)
                is_new = cust["visits"] == 0
                cust["visits"] += 1

                svc = random.choices(list(SERVICES), SERVICE_MIX)[0]
                if svc == "Hand stripping" and cust["coat"] != "wire":
                    svc = "Full groom (bath + cut)"
                if svc == "Puppy intro" and not is_new:
                    svc = "Bath & brush"
                price, dur = SERVICES[svc][cust["size"]]

                channel = random.choices(CHANNELS, CHANNEL_W)[0]
                lead = 0 if channel == "walk_in" else min(60, int(random.expovariate(1 / 9)) + 1)
                hour = random.choice([9, 9, 10, 10, 11, 12, 13, 14, 14, 15, 16, 17])
                reminder = channel != "walk_in" and random.random() < 0.38  # manual today

                p_noshow = 0.065 * CHANNEL_NOSHOW[channel]
                p_noshow *= 1.6 if is_new else 1.0
                p_noshow *= 1.0 + min(lead, 45) / 45  # long lead time -> forgotten
                p_noshow *= 0.55 if reminder else 1.0  # ESTIMATE: reminders cut no-shows
                p_noshow *= cust["flaky"]
                p_late = 0.05 * (0.8 if reminder else 1.0)
                r = random.random()
                status = "no_show" if r < p_noshow else ("late_cancel" if r < p_noshow + p_late else "completed")

                prior_ns = cust["no_shows"]
                if status == "no_show":
                    cust["no_shows"] += 1
                appt_id += 1
                appts.append({
                    "appointment_id": f"A{appt_id:06d}", "salon_id": sid, "city": city,
                    "customer_id": cust["customer_id"], "is_new_customer": is_new,
                    "prior_no_shows": prior_ns,
                    "breed": cust["breed"], "dog_size": cust["size"], "coat_type": cust["coat"],
                    "service": svc, "list_price_eur": price, "duration_min": dur,
                    "booking_channel": channel,
                    "booking_date": (day - timedelta(days=lead)).isoformat(),
                    "appointment_date": day.isoformat(),
                    "appointment_hour": hour, "lead_time_days": lead,
                    "reminder_sent": reminder, "status": status,
                    "revenue_eur": price if status == "completed" else 0,
                    "lost_revenue_eur": price if status in ("no_show", "late_cancel") else 0,
                    "data_label": "synthetic",
                })

            # ---------------------------------------- inbound messages ----
            n_msgs = max(0, int(random.gauss(fte * 6.5 * demand * SEASON[day.month] * wd, 3)))
            for _ in range(n_msgs):
                cat = random.choices(
                    ["booking_request", "price_question", "reschedule_cancel",
                     "availability_question", "breed_coat_question", "complaint", "other"],
                    [0.31, 0.21, 0.16, 0.14, 0.09, 0.03, 0.06])[0]
                ch = random.choices(["phone", "whatsapp", "instagram_dm", "email", "website_form"],
                                    [0.30, 0.33, 0.15, 0.10, 0.12])[0]
                hour = int(random.triangular(6, 23, 12))
                open_now = 9 <= hour < 18
                # Groomers answer between dogs -> slow replies, slower after hours
                base = random.lognormvariate(4.3, 0.9) if open_now else random.lognormvariate(6.2, 0.6)
                if ch == "phone":
                    resp = 0 if open_now else None  # after-hours calls are missed
                else:
                    resp = round(min(base, 2880), 1)
                handle = round(random.uniform(2.5, 7.5), 1)  # ESTIMATE minutes of staff time
                answered_within_1h = resp is not None and resp <= 60
                conv_p = {"booking_request": 0.78, "availability_question": 0.55,
                          "price_question": 0.35, "breed_coat_question": 0.30}.get(cat, 0.0)
                conv_p *= 1.0 if answered_within_1h else 0.6
                enq_id += 1
                enquiries.append({
                    "message_id": f"M{enq_id:06d}", "salon_id": sid, "city": city,
                    "received_at": datetime(day.year, day.month, day.day, hour,
                                            random.randint(0, 59)).isoformat(timespec="minutes"),
                    "channel": ch, "category": cat,
                    "language": random.choices(["de", "en", "other"], [0.78, 0.19, 0.03])[0],
                    "within_opening_hours": open_now,
                    "missed_call": ch == "phone" and not open_now,
                    "first_response_min": "" if resp is None else resp,
                    "staff_handling_min": handle,
                    "converted_to_booking": random.random() < conv_p,
                    "data_label": "synthetic",
                })

    write("appointments.csv", appts)
    write("inbound_messages.csv", enquiries)


if __name__ == "__main__":
    main()
