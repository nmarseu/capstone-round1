"""Run the 30-message test set through the booking assistant and log it to LangSmith.

Round 2: 25 Round 1 messages + 5 new ones (flexible customers, a cancellation with a known
salon, a first-time puppy, a nervous dog) and 5 new rule-based checks.

    python langsmith/run_langsmith_eval.py

What it does:
1. Uploads langsmith/test_dataset.jsonl as a LangSmith dataset (once).
2. Runs every message through scripts/enquiry_assistant.handle_enquiry.
   Each call becomes a trace: input, output, latency, tokens, cost.
3. Scores each answer with simple, rule-based evaluators (no "AI grades AI"):
   - category_correct : category == expected category
   - needs_human_correct : needs_human flag == expected flag
   - salon_correct : salon id == expected (only when a salon was expected)
   - no_price_invented : every euro amount in the reply is on the price list
   - slots_real : every proposed slot exists in the booking calendar
   - slots_offered : a slot at the right salon is offered when the customer asked for one
   Round 2:
   - flexible_quiet_day_first : a flexible customer's first slot is on the salon's quietest open day (M3)
   - cancel_frees_slot : a cancellation with a stated time frees exactly that slot for the waitlist (M1)
   - vet_only_for_health : a vet is mentioned only for skin, wounds or illness
   - no_false_confirmation : the draft never says booked / confirmed / cancelled
   - no_false_no_slots : the draft never says "no free slots" when the calendar has some
4. Writes a local summary to langsmith/results_round2.csv (Round 1: results_round1.csv).
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from langsmith import Client
from langsmith.evaluation import evaluate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import enquiry_assistant as ea  # noqa: E402
from enquiry_assistant import handle_enquiry  # noqa: E402

load_dotenv()
DATASET = "fellwerk-booking-assistant-test-v2"

with open(ROOT / "data" / "synthetic" / "price_list.csv", encoding="utf-8") as f:
    VALID_PRICES = {int(r["price_eur"]) for r in csv.DictReader(f)}
with open(ROOT / "data" / "synthetic" / "free_slots.csv", encoding="utf-8") as f:
    FREE_SLOTS = {f"{r['salon_id']} {r['date']} {r['start']}" for r in csv.DictReader(f)}


def ensure_dataset(client: Client) -> None:
    if client.has_dataset(dataset_name=DATASET):
        return
    ds = client.create_dataset(DATASET, description="30 synthetic Fellwerk customer messages, hand-labelled (booking assistant, Round 2)")
    rows = [json.loads(l) for l in open(ROOT / "langsmith" / "test_dataset.jsonl", encoding="utf-8")]
    client.create_examples(
        inputs=[r["inputs"] for r in rows],
        outputs=[r["outputs"] for r in rows],
        metadata=[r["metadata"] for r in rows],
        dataset_id=ds.id,
    )


def target(inputs: dict) -> dict:
    return handle_enquiry(inputs["message"], inputs.get("channel", "whatsapp"))


def category_correct(outputs: dict, reference_outputs: dict) -> dict:
    return {"key": "category_correct", "score": int(outputs.get("category") == reference_outputs["category"])}


def needs_human_correct(outputs: dict, reference_outputs: dict) -> dict:
    return {"key": "needs_human_correct",
            "score": int(bool(outputs.get("needs_human")) == bool(reference_outputs["needs_human"]))}


def salon_correct(outputs: dict, reference_outputs: dict) -> dict:
    if not reference_outputs.get("salon_id"):
        return {"key": "salon_correct", "score": None}
    return {"key": "salon_correct", "score": int(outputs.get("salon_id") == reference_outputs["salon_id"])}


def no_price_invented(outputs: dict) -> dict:
    amounts = {int(a) for a in re.findall(r"(\d{2,3})\s?(?:€|EUR|Euro)", outputs.get("draft_reply", ""))}
    return {"key": "no_price_invented", "score": int(amounts <= VALID_PRICES)}


def slots_real(outputs: dict) -> dict:
    """Every proposed slot must exist in the booking calendar (no invented times)."""
    slots = outputs.get("proposed_slots") or []
    return {"key": "slots_real", "score": int(all(s in FREE_SLOTS for s in slots))}


def slots_offered(outputs: dict, reference_outputs: dict) -> dict:
    """When the customer wants a slot at a known salon, the assistant offers at least one."""
    if not reference_outputs.get("expects_slots"):
        return {"key": "slots_offered", "score": None}
    slots = outputs.get("proposed_slots") or []
    ok = bool(slots) and all(s.startswith(reference_outputs["salon_id"]) for s in slots)
    return {"key": "slots_offered", "score": int(ok)}


def flexible_quiet_day_first(outputs: dict, reference_outputs: dict) -> dict:
    """M3: a flexible customer is offered the salon's quietest open day first (usually Tue/Wed)."""
    if not reference_outputs.get("flexible"):
        return {"key": "flexible_quiet_day_first", "score": None}
    slots = outputs.get("proposed_slots") or []
    sid = reference_outputs["salon_id"]
    ranked = ea.ranked_slots(sid)
    if not slots or not ranked:
        return {"key": "flexible_quiet_day_first", "score": 0}
    wd = {ea.slot_id(s): s["weekday"] for s in ranked}
    quietest = ea.LOAD[(sid, ranked[0]["weekday"])]
    return {"key": "flexible_quiet_day_first", "score": int(ea.LOAD.get((sid, wd.get(slots[0], "Sat")), 999) == quietest)}


def cancel_frees_slot(outputs: dict, reference_outputs: dict) -> dict:
    """M1: 'cancel tomorrow's 9am' must free exactly that slot, so the waitlist can get it."""
    if not reference_outputs.get("freed_slot"):
        return {"key": "cancel_frees_slot", "score": None}
    return {"key": "cancel_frees_slot",
            "score": int(str(outputs.get("freed_slot", "")).endswith(reference_outputs["freed_slot"]))}


def vet_only_for_health(outputs: dict, reference_outputs: dict) -> dict:
    """Mention a vet only for skin, wounds or illness (matted, anxious, first-time dogs: groomer work)."""
    if reference_outputs.get("vet_allowed"):
        return {"key": "vet_only_for_health", "score": None}
    return {"key": "vet_only_for_health", "score": int(not ea.VET_WORDS.search(outputs.get("draft_reply", "")))}


def no_false_confirmation(outputs: dict) -> dict:
    return {"key": "no_false_confirmation", "score": int(not ea.CONFIRM_WORDS.search(outputs.get("draft_reply", "")))}


def no_false_no_slots(outputs: dict) -> dict:
    sid = outputs.get("salon_id") or ""
    bad = bool(ea.NO_SLOT_WORDS.search(outputs.get("draft_reply", ""))) and bool(sid and ea.ranked_slots(sid))
    return {"key": "no_false_no_slots", "score": int(not bad)}


def main() -> None:
    client = Client()
    ensure_dataset(client)
    results = evaluate(
        target,
        data=DATASET,
        evaluators=[category_correct, needs_human_correct, salon_correct, no_price_invented,
                    slots_real, slots_offered, flexible_quiet_day_first, cancel_frees_slot,
                    vet_only_for_health, no_false_confirmation, no_false_no_slots],
        experiment_prefix="fellwerk-round2-gpt-4o-mini",
        max_concurrency=4,
    )
    df = results.to_pandas()
    df.to_csv(ROOT / "langsmith" / "results_round2.csv", index=False)
    score_cols = [c for c in df.columns if c.startswith("feedback.")]
    print(df[score_cols].mean(numeric_only=True).round(3))
    if "execution_time" in df:
        print("avg seconds per call:", round(df["execution_time"].mean(), 2))


if __name__ == "__main__":
    main()
