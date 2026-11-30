"""Module 2: AI booking assistant. The AI step used by the n8n POC and the LangSmith test.

Input : one customer message (WhatsApp, Instagram DM, email or web form) + the free
        slots from the booking calendar.
Output: JSON with intent, extracted dog/salon details, up to 3 proposed free slots,
        one fitting add-on (upsell), a reply in the customer's language, and a
        needs_human flag.

Pilot rule: the AI proposes, a person confirms. It never books, cancels or promises a
slot by itself. After the pilot, simple bookings (known customer, free slot, no flags)
can be confirmed automatically if the success criteria are met.
"""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from langsmith import traceable
from langsmith.wrappers import wrap_openai
from openai import OpenAI

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

CATEGORIES = [
    "booking_request", "price_question", "reschedule_cancel",
    "availability_question", "breed_coat_question", "complaint", "other",
]


def _rows(name: str) -> list[dict]:
    with open(ROOT / "data" / "synthetic" / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def price_table() -> str:
    return "\n".join(["service | size | price EUR | minutes"] + [
        f"{r['service']} | {r['dog_size']} | {r['price_eur']} | {r['duration_min']}" for r in _rows("price_list.csv")])


def salon_table() -> str:
    return "\n".join(f"{r['salon_id']}: {r['salon_name']} ({r['city']}, {r['district']})" for r in _rows("salons.csv"))


def slot_table(slots: list[dict] | None = None) -> str:
    slots = slots if slots is not None else _rows("free_slots.csv")
    return "\n".join(f"{s['salon_id']} | {s['weekday']} {s['date']} | {s['start']} | up to size {s['max_dog_size']}"
                     for s in slots)


SYSTEM_PROMPT = f"""You are the booking assistant of Fellwerk, a chain of 10 dog grooming
salons in Germany (head office Berlin). Opening hours: Tue-Sat 9:00-18:00. Today is Mon 30 Nov 2026.

Read ONE customer message and return ONLY a JSON object with these keys:
- category: one of {CATEGORIES}
- breed: dog breed if mentioned, else ""
- dog_size: "S", "M" or "L" if you can tell from the breed or text, else ""
- salon_id: salon id if the customer names a salon, district or city, else ""
- language: "de", "en" or "other" (language of the customer)
- proposed_slots: list of up to 3 slots copied EXACTLY from the free-slot list, as
  "SALON_ID YYYY-MM-DD HH:MM", only for booking/availability/reschedule requests where
  the salon is known; else []
- upsell: one add-on service from the price list that fits the dog (e.g. de-shedding for
  double coats like Golden Retriever, Husky, Aussie, Samoyed; nail trim & paws as a small
  extra), or "" if nothing fits or the message is a complaint/cancellation
- needs_human: true if it is a complaint, a health/skin/injury issue, a heavily matted
  coat, an anxious or aggressive dog, a billing dispute, or you are unsure
- draft_reply: a short, friendly reply in the customer's language, signed "Ihr Fellwerk-Team"
  (German) or "Your Fellwerk team" (English)

Rules:
1. Only use prices from the price list. Say "ab"/"from": the final price depends on coat condition.
2. Only offer times from the free-slot list for that salon. Never invent a time.
3. Never say a booking is confirmed. Say: "Sag uns kurz, welcher Termin passt, wir bestaetigen ihn dann" /
   "Tell us which slot suits you and we'll confirm it".
4. Mention the upsell in one short, optional sentence. Never push it.
5. Never give medical advice. For skin, injury or health questions, suggest a vet visit.
6. If the salon is unclear, ask which salon the customer prefers (and propose no slots).
7. Do not ask for personal data beyond name, dog's name and preferred time.

Price list:
{price_table()}

Salons:
{salon_table()}

Free slots (from the booking calendar):
{slot_table()}
"""

_client: OpenAI | None = None


def client() -> OpenAI:
    global _client
    if _client is None:
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY is missing. Copy .env.example to .env and add your key.")
        _client = wrap_openai(OpenAI())  # every call is traced to LangSmith
    return _client


@traceable(name="fellwerk_booking_assistant", run_type="chain")
def handle_enquiry(message: str, channel: str = "whatsapp") -> dict:
    if not message or not message.strip():
        return {"category": "other", "needs_human": True, "proposed_slots": [], "upsell": "",
                "draft_reply": "", "error": "empty message"}
    resp = client().chat.completions.create(
        model=MODEL,
        temperature=0.2,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Channel: {channel}\nMessage:\n{message}"},
        ],
    )
    try:
        out = json.loads(resp.choices[0].message.content)
    except json.JSONDecodeError:
        out = {"category": "other", "needs_human": True, "proposed_slots": [], "upsell": "",
               "draft_reply": "", "error": "invalid JSON"}
    if out.get("category") not in CATEGORIES:
        out["category"] = "other"
        out["needs_human"] = True
    out.setdefault("proposed_slots", [])
    return out


if __name__ == "__main__":
    print(json.dumps(handle_enquiry(
        "Hallo, habt ihr diese Woche was frei in Kreuzberg? Golden Retriever, einmal komplett."),
        ensure_ascii=False, indent=2))
