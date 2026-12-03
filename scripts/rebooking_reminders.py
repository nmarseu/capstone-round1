"""M1 rebooking reminders: four weeks after a dog's last visit, the owner gets an invitation to book again.

    python scripts/rebooking_reminders.py 2026-12-01

Same rule as the n8n Code node "Rebooking reminders (M1)" (daily branch, 8:00):
1. Dogs whose last visit was exactly 28 days ago (four weeks: same weekday, salons are open Tue-Sat).
2. Only with reminder consent (GDPR) and only if no next visit is booked yet.
3. Offer two free slots at the dog's salon that fit the dog's size, after today:
   slot 1 = the quietest day (M3: fill Tue/Wed first), slot 2 = the dog's favourite weekday if there is one,
   otherwise the next quietest. Dogs of the same salon start at different slots, so the offers spread out.
4. A template text (no AI: no cost, nothing invented), in the owner's language.
5. Saved as a DRAFT for the front desk (tab 'reminders'). Nothing is sent automatically in the pilot.
Output: data/synthetic/reminders_<date>.csv
"""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SYN = ROOT / "data" / "synthetic"
SIZE = {"S": 1, "M": 2, "L": 3}
DE_DAY = {"Tue": "Di", "Wed": "Mi", "Thu": "Do", "Fri": "Fr", "Sat": "Sa"}


def fmt_slot(s: dict, lang: str) -> str:
    d = date.fromisoformat(s["date"])
    return (f"{DE_DAY[s['weekday']]} {d:%d.%m.} um {s['start']}" if lang == "de"
            else f"{s['weekday']} {d:%d %b} at {s['start']}")


def reminders(today: date, dogs: list[dict], slots: list[dict], load: dict, salons: dict) -> list[dict]:
    due_day = (today - timedelta(days=28)).isoformat()
    due = [d for d in dogs if d["last_visit"] == due_day and str(d["reminder_consent"]) == "True"
           and not d["next_booking"]]
    due.sort(key=lambda d: d["dog_id"])
    seen: dict[str, int] = {}
    out = []
    for dog in due:
        sid = dog["salon_id"]
        fit = [s for s in slots if s["salon_id"] == sid and s["date"] > today.isoformat()
               and SIZE[s["max_dog_size"]] >= SIZE[dog["dog_size"]]]
        fit.sort(key=lambda s: (load.get(f"{sid}|{s['weekday']}", 100), s["date"], s["start"]))
        i = seen.get(sid, 0)
        seen[sid] = i + 1
        picks = []
        if fit:
            picks.append(fit[i % len(fit)])
            fav = [s for s in fit if s["weekday"] == dog["preferred_weekday"] and s is not picks[0]]
            rest = [s for s in fit if s is not picks[0]]
            if fav or rest:
                picks.append((fav or rest)[i % len(fav or rest)])
        lang = dog["language"]
        salon = salons[sid]
        weeks = int(dog["usual_interval_weeks"])
        if lang == "de":
            offer = " oder ".join(f"({k}) {fmt_slot(s, 'de')}" for k, s in enumerate(picks, 1))
            text = (f"Hallo {dog['owner_first_name']}, vor vier Wochen war {dog['dog_name']} bei uns in {salon}. "
                    f"Fuer {dog['breed']} empfehlen wir etwa alle {weeks} Wochen einen Termin. "
                    + (f"Freie Termine: {offer}. Antworte einfach mit 1 oder 2, wir bestaetigen dann. "
                       if picks else "Schreib uns, wann es dir passt. ")
                    + "Keine Erinnerungen mehr? Antworte STOPP. Dein Fellwerk-Team")
        else:
            offer = " or ".join(f"({k}) {fmt_slot(s, 'en')}" for k, s in enumerate(picks, 1))
            text = (f"Hi {dog['owner_first_name']}, {dog['dog_name']} visited us at {salon} four weeks ago. "
                    f"For a {dog['breed']} we recommend a groom about every {weeks} weeks. "
                    + (f"Free slots: {offer}. Just reply 1 or 2 and we'll confirm. " if picks
                       else "Tell us when suits you. ")
                    + "No more reminders? Reply STOP. Your Fellwerk team")
        out.append({"created_on": today.isoformat(), "dog_id": dog["dog_id"], "dog_name": dog["dog_name"],
                    "owner_first_name": dog["owner_first_name"], "salon_id": sid, "last_visit": dog["last_visit"],
                    "channel": dog["preferred_channel"], "language": lang,
                    "offered_slots": "; ".join(f"{s['salon_id']} {s['date']} {s['start']}" for s in picks),
                    "reminder_draft": text, "status": "DRAFT - front desk sends"})
    return out


def main() -> None:
    today = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date(2026, 12, 1)
    dogs = pd.read_csv(SYN / "dogs.csv", dtype=str, keep_default_na=False).to_dict("records")
    slots = pd.read_csv(SYN / "free_slots.csv", dtype=str).to_dict("records")
    wl = pd.read_csv(SYN / "weekday_load.csv")
    load = {f"{r.salon_id}|{r.weekday}": float(r.booked_pct) for r in wl.itertuples()}
    salons = pd.read_csv(SYN / "salons.csv").set_index("salon_id").salon_name.to_dict()
    out = pd.DataFrame(reminders(today, dogs, slots, load, salons))
    path = SYN / f"reminders_{today}.csv"
    out.to_csv(path, index=False)
    print(f"{len(out)} reminder drafts for {today} -> {path.relative_to(ROOT)}")
    if len(out):
        print(out.groupby("salon_id").size().to_string())
        print(out.reminder_draft.iloc[0])


if __name__ == "__main__":
    main()
