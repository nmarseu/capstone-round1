"""Enquiry assistant: the one AI step used by the n8n POC and the LangSmith test.

Input : one customer message (WhatsApp, Instagram DM, email or web form).
Output: JSON with category, extracted dog/salon details, a draft reply in the
        customer's language, and a needs_human flag.

The AI never books, cancels or promises anything. A front-desk person reads the
draft, edits it if needed, and sends it. That is the "human in the loop".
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


def _price_table() -> str:
    lines = ["service | size | price EUR | minutes"]
    with open(ROOT / "data" / "synthetic" / "price_list.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            lines.append(f"{r['service']} | {r['dog_size']} | {r['price_eur']} | {r['duration_min']}")
    return "\n".join(lines)


def _salon_table() -> str:
    with open(ROOT / "data" / "synthetic" / "salons.csv", encoding="utf-8") as f:
        return "\n".join(f"{r['salon_id']}: {r['salon_name']} ({r['city']})" for r in csv.DictReader(f))


SYSTEM_PROMPT = f"""You are the front-desk assistant of Fellwerk, a chain of 10 dog grooming
salons in Germany (head office Berlin). Opening hours: Tue-Sat 9:00-18:00.

Your job: read ONE customer message and return ONLY a JSON object with these keys:
- category: one of {CATEGORIES}
- breed: dog breed if mentioned, else ""
- dog_size: "S", "M" or "L" if you can tell from the breed or text, else ""
- salon_id: salon id if the customer names a salon, district or city, else ""
- language: "de", "en" or "other" (language of the customer)
- needs_human: true if it is a complaint, a health/skin/injury issue, a heavily
  matted coat, an anxious/aggressive dog, a billing dispute, or you are unsure
- draft_reply: a short, friendly reply in the customer's language, signed "Ihr Fellwerk-Team"
  (German) or "Your Fellwerk team" (English)

Rules:
1. Only use prices from the price list below. Say "ab" / "from" and that the final
   price depends on coat condition. Never invent a price or a service.
2. Never confirm a booking, cancellation or time slot. Say a colleague will confirm it.
3. Never give medical advice. For skin, injury or health questions, suggest a vet visit.
4. If the salon is unclear, ask which salon the customer prefers.
5. Do not ask for personal data beyond name, dog's name and preferred time.

Price list:
{_price_table()}

Salons:
{_salon_table()}
"""

_client: OpenAI | None = None


def client() -> OpenAI:
    global _client
    if _client is None:
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY is missing. Copy .env.example to .env and add your key.")
        _client = wrap_openai(OpenAI())  # every call is traced to LangSmith
    return _client


@traceable(name="fellwerk_enquiry_assistant", run_type="chain")
def handle_enquiry(message: str, channel: str = "whatsapp") -> dict:
    if not message or not message.strip():
        return {"category": "other", "needs_human": True, "draft_reply": "", "error": "empty message"}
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
        out = {"category": "other", "needs_human": True, "draft_reply": "", "error": "invalid JSON"}
    if out.get("category") not in CATEGORIES:
        out["category"] = "other"
        out["needs_human"] = True
    return out


if __name__ == "__main__":
    print(json.dumps(handle_enquiry(
        "Hallo, was kostet ein Schnitt für meinen Pudel in Kreuzberg?"), ensure_ascii=False, indent=2))
