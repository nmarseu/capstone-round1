"""Write docs/data.json for the booking landing page (docs/index.html, served by GitHub Pages).

    python scripts/build_landing_page.py

The page shows the salons, their free slots (quietest days marked, M3) and the price list. Submitting the form
POSTs to the n8n webhook, so the request goes through the same booking assistant and checks as a WhatsApp
message. Data is SYNTHETIC (free_slots.csv) / ESTIMATE (price_list.csv).
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYN = ROOT / "data" / "synthetic"


def rows(name: str) -> list[dict]:
    with open(SYN / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


load = {(r["salon_id"], r["weekday"]): float(r["booked_pct"]) for r in rows("weekday_load.csv")}
salons = [{"id": r["salon_id"], "name": r["salon_name"], "city": r["city"], "district": r["district"]}
          for r in rows("salons.csv")]
slots = []
for r in rows("free_slots.csv"):
    sid = r["salon_id"]
    avg = sum(load.get((sid, d), 0) for d in ["Tue", "Wed", "Thu", "Fri", "Sat"]) / 5
    slots.append({"salon_id": sid, "date": r["date"], "weekday": r["weekday"], "start": r["start"],
                  "max_dog_size": r["max_dog_size"], "quiet": load.get((sid, r["weekday"]), 100) < avg})
prices = [{"service": r["service"], "dog_size": r["dog_size"], "price_eur": int(r["price_eur"]),
           "duration_min": int(r["duration_min"])} for r in rows("price_list.csv")]
breeds = [("Mixed breed (small)", "S"), ("Mixed breed (medium)", "M"), ("Mixed breed (large)", "L"),
          ("Australian Shepherd", "M"), ("Bernese Mountain Dog", "L"), ("Border Terrier", "S"), ("Chihuahua", "S"),
          ("Cockapoo / Doodle", "M"), ("Dachshund (wire-haired)", "S"), ("French Bulldog", "S"),
          ("Golden Retriever", "L"), ("Goldendoodle", "L"), ("Havanese", "S"), ("Jack Russell Terrier", "S"),
          ("Labrador Retriever", "L"), ("Maltese", "S"), ("Miniature Poodle", "S"), ("Samoyed", "L"),
          ("Schnauzer (miniature)", "S"), ("Shih Tzu", "S"), ("Yorkshire Terrier", "S")]
data = {"salons": salons, "slots": slots, "prices": prices,
        "breeds": [{"breed": b, "size": s} for b, s in breeds],
        "label": "Synthetic demo data (Fellwerk is a capstone case study)"}
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs" / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"wrote docs/data.json: {len(salons)} salons, {len(slots)} slots, {len(prices)} prices")
