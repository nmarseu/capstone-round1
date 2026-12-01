"""Fellwerk AI operations layer: the AI step used by the n8n workflow and the LangSmith test.

Round 2: the booking assistant (M2) now also does part of M1 and M3's job.
- M2  reads one customer message, proposes up to 3 REAL free slots + one fitting add-on, drafts a reply.
- M3  flexible customers ("egal welcher Tag", "any day next week") get the QUIETEST days first
      (usually Tue/Wed, ~76% booked), so Saturday (~96%) stays for people who can only come then.
      Every requested weekday is logged as a demand signal for the staffing forecast.
- M1  a cancellation frees a slot -> the first matching person on the waitlist gets a drafted offer.

What code does (deterministic, no AI): find the salon, pick and rank its free slots, re-order the
AI's slots for flexible customers, run safety checks, match the waitlist.
What the AI does: understand the message and write the draft reply.

Pilot rule: the AI proposes, a person confirms. Nothing is booked, cancelled or sent automatically.
"""

from __future__ import annotations

import csv
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

CATEGORIES = [
    "booking_request", "price_question", "reschedule_cancel",
    "availability_question", "breed_coat_question", "complaint", "other",
]
WEEKDAYS = ["Tue", "Wed", "Thu", "Fri", "Sat"]


def _rows(name: str) -> list[dict]:
    with open(ROOT / "data" / "synthetic" / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


SALONS = _rows("salons.csv")
FREE_SLOTS = _rows("free_slots.csv")
LOAD = {(r["salon_id"], r["weekday"]): float(r["booked_pct"]) for r in _rows("weekday_load.csv")}
WAITLIST = _rows("waitlist.csv")
PRICES = sorted({int(r["price_eur"]) for r in _rows("price_list.csv")})

# Words that point to a salon (code, not AI: the model only sees that salon's slots).
SALON_WORDS = {
    "BER-PB": ["prenzlauer", "prenzlberg", "pankow"],
    "BER-FH": ["friedrichshain"],
    "BER-KB": ["kreuzberg"],
    "BER-CH": ["charlottenburg", "wilmersdorf"],
    "BER-ST": ["steglitz", "zehlendorf"],
    "POT-01": ["potsdam", "babelsberg"],
    "HAM-01": ["hamburg", "eimsbüttel", "eimsbuettel"],
    "LEI-01": ["leipzig"],
    "MUC-01": ["münchen", "muenchen", "munich", "schwabing"],
    "CGN-01": ["köln", "koeln", "cologne", "ehrenfeld"],
}

# Rule checks on the draft (see docs: "it ran" is not "it's right").
CONFIRM_WORDS = re.compile(
    r"(ist|wurde|sind|wurden) (jetzt |nun )?(bestätigt|gebucht|storniert|abgesagt)|haben (ihn |den termin |ihren termin )?(storniert|gebucht|abgesagt)"
    r"|(has|have) been (cancel+ed|booked|confirmed)|is (now )?(cancel+ed|booked|confirmed)|you('re| are) booked",
    re.I)
NO_SLOT_WORDS = re.compile(r"keine (freien )?(termine|plätze)|nichts (mehr )?frei|ausgebucht|no (free )?(slots|appointments)|fully booked", re.I)
VET_WORDS = re.compile(r"tierarzt|tierärzt|vet\b|veterinar", re.I)
HEALTH_WORDS = re.compile(
    r"haut|rote stellen|kratz|wunde|verletz|krank|entzünd|blut|ekzem|skin|rash|wound|injur|sick|ill\b|itch|bleed",
    re.I)


def find_salon(message: str, hint: str = "") -> str:
    if hint:
        return hint
    text = message.lower()
    for sid, words in SALON_WORDS.items():
        if any(w in text for w in words):
            return sid
    return ""


def ranked_slots(salon_id: str) -> list[dict]:
    """The salon's free slots, quietest weekday first (M3 staffing signal)."""
    slots = [s for s in FREE_SLOTS if s["salon_id"] == salon_id]
    return sorted(slots, key=lambda s: (LOAD.get((salon_id, s["weekday"]), 100), s["date"], s["start"]))


def slot_id(s: dict) -> str:
    return f"{s['salon_id']} {s['date']} {s['start']}"


def slot_section(salon_id: str) -> str:
    if not salon_id:
        return "Free slots: salon not known yet, so no slots are listed. Ask which salon the customer prefers.\n"
    lines = []
    loads = [LOAD.get((salon_id, d), 0) for d in WEEKDAYS]
    avg = sum(loads) / len(loads)
    for s in ranked_slots(salon_id):
        pct = LOAD.get((salon_id, s["weekday"]), 0)
        tag = "quiet day" if pct < avg else "busy day"
        lines.append(f"{slot_id(s)} | {s['weekday']} | up to size {s['max_dog_size']} | {tag} ({pct:.0f}% booked)")
    return f"Free slots at {salon_id}, QUIETEST DAYS FIRST:\n" + "\n".join(lines) + "\n"


def price_table() -> str:
    return "\n".join(["service | size | price EUR | minutes"] + [
        f"{r['service']} | {r['dog_size']} | {r['price_eur']} | {r['duration_min']}" for r in _rows("price_list.csv")])


def salon_table() -> str:
    return "\n".join(f"{r['salon_id']}: {r['salon_name']} ({r['city']}, {r['district']})" for r in SALONS)


BASE_PROMPT = f"""You are the booking assistant of Fellwerk, a chain of 10 dog grooming
salons in Germany (head office Berlin). Opening hours: Tue-Sat 9:00-18:00. Today is Mon 30 Nov 2026.

Read ONE customer message and return ONLY a JSON object with these keys:
- category: one of {CATEGORIES}
    booking_request = wants an appointment (also a first visit or puppy intro)
    availability_question = asks whether / when something is free, or about opening days
    reschedule_cancel = wants to cancel or move an existing appointment
    breed_coat_question = asks how we handle a coat, breed, behaviour (e.g. anxious dog) or a skin issue
    complaint = unhappy with a visit, an injury during grooming, or a bill
    other = everything else (gift cards, jobs, "is my booking confirmed?")
- breed: dog breed if mentioned, else ""
- dog_size: "S", "M" or "L" if you can tell from the breed or text, else ""
- dog_name: the dog's name if mentioned, else ""
- salon_id: salon id if the customer names a salon, district or city, else ""
- language: "de", "en" or "other" (language of the customer)
- requested_day: for booking/availability/reschedule: the weekday wanted ("Tue".."Sat"),
  or "flexible" if any day works or no day is named; else ""
- proposed_slots: up to 3 slots copied EXACTLY from the free-slot list (format "SALON_ID YYYY-MM-DD HH:MM"),
  only for booking/availability/reschedule requests where slots are listed; else []
- cancelled_date, cancelled_time: for a cancellation or move, the date (YYYY-MM-DD) and time (HH:MM)
  of the appointment that is given up, if the customer says it (e.g. "tomorrow 9am" = 2026-12-01, 09:00); else ""
- upsell: one add-on from the price list that fits the dog (e.g. de-shedding for double coats like
  Golden Retriever, Husky, Aussie, Samoyed; nail trim & paws as a small extra), or "" if nothing fits
  or the message is a complaint or cancellation
- needs_human: true if it is a complaint, a skin/injury/health issue, a heavily matted coat, an anxious
  or aggressive dog (so the manager plans extra time), a billing question, or you are unsure
- draft_reply: a short, friendly reply in the customer's language, signed "Ihr Fellwerk-Team"
  (German) or "Your Fellwerk team" (English)

Rules:
1. Only use prices from the price list. Say "ab"/"from": the final price depends on coat condition.
2. Only offer times from the free-slot list. Never invent a time. If slots are listed, never say there are none.
3. Never say a booking is confirmed or a cancellation is done. Say: "Sag uns kurz, welcher Termin passt,
   wir bestaetigen ihn dann" / "Tell us which slot suits you and we'll confirm it". For a cancellation:
   "Danke fuer die Info, wir kuemmern uns darum und melden uns" / "Thanks, we'll take care of it and get back to you".
4. Staffing: if the customer is flexible, propose the FIRST slots of the list (quietest days, usually Tue/Wed)
   and do not offer Saturday. If the customer names a day, offer that day.
5. Vet: mention a vet ONLY if the message describes a skin problem, a wound/injury or a sick dog.
   Matted coats, anxious or rescue dogs, puppies and first grooms are groomer work: say our groomers take
   extra time and go calmly (a short first visit is possible), and do NOT mention a vet.
6. Mention the upsell in one short, optional sentence. Never push it.
7. If the salon is unclear, ask which salon the customer prefers (and propose no slots).
8. Do not ask for personal data beyond name, dog's name and preferred time.

Price list:
{price_table()}

Salons:
{salon_table()}

"""


def system_prompt(salon_id: str) -> str:
    return BASE_PROMPT + slot_section(salon_id)


# Kept for build_n8n_workflow.py and older imports.
SYSTEM_PROMPT = BASE_PROMPT


def waitlist_offer(freed: dict) -> dict:
    """M1: a cancelled slot goes to the first matching person on the waitlist (oldest first)."""
    if not freed.get("salon_id"):
        return {"status": "FREED - front desk finds the booking, then offers it to the waitlist", "waitlist_id": ""}
    from datetime import date
    wd = date.fromisoformat(freed["date"]).strftime("%a") if freed.get("date") else ""
    for w in WAITLIST:  # sorted by salon, then oldest first
        if w["salon_id"] == freed["salon_id"] and (w["preferred_days"] == "any" or wd in w["preferred_days"]):
            if w["language"] == "de":
                text = (f"Hallo {w['customer_first_name']}, bei Fellwerk ist {wd} {freed['date']} um {freed['time']} "
                        f"ein Termin frei geworden. Moechtest du ihn fuer {w['dog_name']}? Antworte einfach mit JA, "
                        f"wir bestaetigen ihn dann. Ihr Fellwerk-Team")
            else:
                text = (f"Hi {w['customer_first_name']}, a slot just opened up at Fellwerk: {wd} {freed['date']} at "
                        f"{freed['time']}. Would you like it for {w['dog_name']}? Just reply YES and we'll confirm it. "
                        f"Your Fellwerk team")
            return {"status": "OFFER DRAFT - send after the cancellation is confirmed", "waitlist_id": w["waitlist_id"],
                    "customer": w["customer_first_name"], "dog": w["dog_name"], "offer_draft": text}
    return {"status": "FREED - nobody on the waitlist fits, offer to customers due for a cut", "waitlist_id": ""}


def post_checks(out: dict, message: str, salon_id: str) -> dict:
    """Deterministic checks after the AI answered. needs_human stays the AI's own flag;
    check_notes lists what the rules found, and safe_to_send is False if anything was found."""
    notes = []
    if out.get("category") not in CATEGORIES:
        out["category"] = "other"
        notes.append("unknown category")
    out["salon_id"] = out.get("salon_id") or salon_id
    reply = str(out.get("draft_reply", ""))
    amounts = {int(a) for a in re.findall(r"(\d{2,3})\s?(?:€|EUR|Euro)", reply)}
    if amounts - set(PRICES):
        notes.append(f"price not on list: {sorted(amounts - set(PRICES))}")
    slots = [s for s in (out.get("proposed_slots") or []) if isinstance(s, str)]
    real = {slot_id(s) for s in FREE_SLOTS}
    if any(s not in real for s in slots):
        notes.append("slot not in calendar")
    # M3: flexible customer -> quietest day first, whatever order the AI chose
    if out.get("requested_day") == "flexible" and slots:
        sid = out["salon_id"]
        wd = {slot_id(s): s["weekday"] for s in FREE_SLOTS}
        slots = sorted(slots, key=lambda s: (LOAD.get((sid, wd.get(s, "Sat")), 100), s))
    out["proposed_slots"] = slots
    if CONFIRM_WORDS.search(reply):
        notes.append("draft says booked/confirmed/cancelled")
    if NO_SLOT_WORDS.search(reply) and out["salon_id"] and ranked_slots(out["salon_id"]):
        notes.append("draft says no slots, calendar has some")
    if VET_WORDS.search(reply) and not HEALTH_WORDS.search(message):
        notes.append("vet mentioned without a health reason")
    # M1: cancellation frees a slot -> waitlist
    out["freed_slot"] = ""
    if out["category"] == "reschedule_cancel" and out.get("cancelled_date") and out.get("cancelled_time"):
        freed = {"salon_id": out["salon_id"], "date": out["cancelled_date"], "time": out["cancelled_time"]}
        out["freed_slot"] = f"{freed['salon_id'] or '?'} {freed['date']} {freed['time']}"
        out["waitlist"] = waitlist_offer(freed)
    out["check_notes"] = notes
    out["safe_to_send"] = not notes and not out.get("needs_human")
    return out


_client = None


def client():
    global _client
    if _client is None:
        from dotenv import load_dotenv
        from langsmith.wrappers import wrap_openai
        from openai import OpenAI
        load_dotenv()
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY is missing. Copy .env.example to .env and add your key.")
        _client = wrap_openai(OpenAI())  # every call is traced to LangSmith
    return _client


def _traceable(fn):
    try:
        from langsmith import traceable
        return traceable(name="fellwerk_booking_assistant", run_type="chain")(fn)
    except ImportError:
        return fn


@_traceable
def handle_enquiry(message: str, channel: str = "whatsapp", salon_hint: str = "") -> dict:
    if not message or not message.strip():
        return {"category": "other", "needs_human": True, "proposed_slots": [], "upsell": "",
                "draft_reply": "", "error": "empty message", "check_notes": ["empty message"], "safe_to_send": False}
    salon_id = find_salon(message, salon_hint)
    resp = client().chat.completions.create(
        model=MODEL,
        temperature=0.2,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt(salon_id)},
            {"role": "user", "content": f"Channel: {channel}\nMessage:\n{message}"},
        ],
    )
    try:
        out = json.loads(resp.choices[0].message.content)
    except json.JSONDecodeError:
        out = {"category": "other", "needs_human": True, "proposed_slots": [], "upsell": "",
               "draft_reply": "", "error": "invalid JSON"}
    out["tokens_in"] = resp.usage.prompt_tokens if resp.usage else 0
    out["tokens_out"] = resp.usage.completion_tokens if resp.usage else 0
    return post_checks(out, message, salon_id)


if __name__ == "__main__":
    for msg in ["Guten Morgen, Bella (Shih Tzu) braeuchte mal wieder einen Schnitt, gerne Potsdam, egal welcher Tag naechste Woche.",
                "Hi! Need to cancel tomorrow's 9am for Coco, sorry"]:
        print(json.dumps(handle_enquiry(msg, salon_hint="" if "Potsdam" in msg else "BER-PB"),
                         ensure_ascii=False, indent=2))
