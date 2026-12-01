# LangSmith monitoring sample

Goal: show Chleo that the AI is **not a black box**. Every request, every answer, every second and every cent is visible.

## What is here
| File | What |
|---|---|
| `test_dataset.jsonl` | 30 synthetic customer messages (25 from Round 1 + 5 added in Round 2: flexible customers, a cancellation with a known salon, a first-time puppy, a nervous dog) (German + English) with the **correct answer** written by hand: category, breed, size, salon, language, needs_human, and whether a slot should be offered. Same as `data/synthetic/enquiry_test_set.csv` |
| `run_langsmith_eval.py` | Uploads the dataset to LangSmith, runs every message through the **booking assistant** (Module 2, `scripts/enquiry_assistant.py`, same prompt as the n8n workflow, with the free slots from `data/synthetic/free_slots.csv`) and scores the answers |
| `results_round1.csv` / `results_round2.csv` | Written by the script: one row per message with output, scores, latency (Round 2 also tokens) |
| `screenshots/` | Trace screenshots from LangSmith: input, output, time, tokens, cost |

## How the answers are scored
Simple rules, **no AI grading AI** (lesson from the last cohort):
- `category_correct`: category equals the hand label
- `needs_human_correct`: the "send to a person" flag equals the hand label (complaints, health issues, matted coats, anxious dogs must be flagged)
- `salon_correct`: right salon when the customer named one
- `no_price_invented`: every € amount in the draft is on the real price list
- `slots_real`: every proposed slot exists in the booking calendar (no invented times)
- `slots_offered`: when the customer asked for a slot at a known salon, at least one slot at that salon is offered

Added in Round 2 (from the teacher's feedback and our own "what went wrong" table):
- `flexible_quiet_day_first` (M3): a flexible customer's first proposed slot is on the salon's quietest open day
- `cancel_frees_slot` (M1): "cancel tomorrow's 9am" frees exactly that slot for the waitlist
- `vet_only_for_health`: a vet is mentioned only for skin, wounds or illness
- `no_false_confirmation`: the draft never says booked / confirmed / cancelled
- `no_false_no_slots`: the draft never says "no free slots" when the calendar has some

The test set is kept aside: it is **not** used to tune the prompt.

## Run it
```bash
pip install -r requirements.txt
cp .env.example .env   # add OPENAI_API_KEY and LANGSMITH_API_KEY (EU account: set LANGSMITH_ENDPOINT to the EU URL)
python langsmith/run_langsmith_eval.py
```
Then open smith.langchain.com (or eu.smith.langchain.com for EU accounts) → project `fellwerk-capstone` → each trace shows input, output, latency, tokens and cost. The experiment page shows the eleven scores across all 30 messages.

## Round 2 results

Run on 1 Dec 2026, gpt-4o-mini, experiment `fellwerk-round2-gpt-4o-mini-81c9a74b` (EU LangSmith), dataset `fellwerk-booking-assistant-test-v2`. Full rows: [`results_round2.csv`](results_round2.csv).

**What changed between the runs:** slots pre-filtered in code to the salon the customer named (10 instead of 100) and ranked quietest weekday first; sharper category definitions; the vet rule; new output fields (requested day, cancelled date/time). The prompt was **not** tuned on the test messages.

| Check | Round 1 (25 msgs) | Round 2, same 25 msgs | Round 2, all 30 msgs |
|---|---|---|---|
| `category_correct` | 84% | **92%** | 93% |
| `needs_human_correct` | 84% | **88%** | 87% |
| `salon_correct` | 100% | 100% | 100% (15) |
| `no_price_invented` | 100% | 100% | 100% |
| `slots_real` | 96% (1 invented) | **100%** | 100% |
| `slots_offered` | 50% (8) | 62% (8) | 75% (12) |
| `vet_only_for_health` (new) | 86% (19 of 22, re-scored: Samoyed, Dachshund, rescue dog) | **100%** | 100% (27) |
| `no_false_confirmation` (new) | 96% (Coco "has been canceled", re-scored) | **100%** | 100% |
| `flexible_quiet_day_first` (new, M3) | – | 100% (3) | **100% (6)** |
| `cancel_frees_slot` (new, M1) | – | 100% (2) | **67% (3)** |
| `no_false_no_slots` (new) | – | 92% | 93% |
| Input tokens per message | ≈ 3,350 | | **≈ 1,550** (only one salon's slots) |
| Time per message | 2.1 s | | 2.7 s average, 2.4 s median |
| Cost per message | $0.00033 | | $0.00032 (≈ €0.0003); $0.0097 for all 30 |

### It ran ≠ it's right: what went wrong in Round 2
| Message | What happened | Caught? |
|---|---|---|
| Bruno, Saturday morning in Prenzlauer Berg; Jack Russell, Friday in Charlottenburg | Draft said Saturday/Friday is **booked out** and offered Tue/Wed, although the calendar has free slots on those days. The staffing rule ("quiet days first") was applied to customers who **named** a day. | ✅ `no_false_no_slots` and `slots_offered` (in n8n the draft is flagged for a person) |
| Ole (Aussie), "Termin für Samstag 14 Uhr" | Read as a cancellation instead of a booking, so a slot was "freed" that was never booked | ✅ `category_correct`; flagged for a person |
| "Oles Termin am Freitag um 13:30 absagen" | Right slot time, **wrong date** (Wed 2 Dec instead of Fri 4 Dec): the model got the weekday → date step wrong | ✅ `cancel_frees_slot` |
| Luna, Rauhaardackel, Golden puppy | Sent to a person although not needed (over-cautious, as in Round 1) | ✅ `needs_human_correct` |

### Fixes for the pilot (not yet re-tested, so the test set stays a fair test)
1. **Weekday → date in code:** give the model a "this week" table (Tue = 2026-12-01 … Sat = 2026-12-05), or let it return only the weekday and compute the date in the Parse node.
2. **Staffing rule only for flexible customers:** say explicitly "if the customer names a day, offer slots on that day first, even on Saturday".
3. **Re-run on 200 real, anonymised messages** in phase 1 of the timeline (target ≥ 85% category, 0 invented prices or slots, which Round 2 already meets on the synthetic set).

## Round 1 results (run on 30 Nov 2026, gpt-4o-mini, 25 messages)
Full rows: [`results_round1.csv`](results_round1.csv). Experiment prefix `fellwerk-gpt-4o-mini`.

| Check | Score | Messages checked |
|---|---|---|
| `category_correct` | **84%** | 25 |
| `needs_human_correct` | **84%** | 25 |
| `salon_correct` | **100%** | 10 (salon named) |
| `no_price_invented` | **100%** | 25 |
| `slots_real` | **96%** (1 invented slot) | 25 |
| `slots_offered` | **50%** | 8 (slot requests) |
| Time per message | **2.1 s** average, 2.0 s median, 3.0 s max | 25 |
| Tokens | 86,670 total (83,853 in, 2,817 out), ≈ 3,350 in + 113 out per message | 25 |
| Cost | **$0.0083 for all 25 messages** ≈ $0.00033 (≈ €0.0003) per message | 25 |

### Screenshots
| File | Shows |
|---|---|
| [`01_experiment_inputs_outputs.jpg`](screenshots/01_experiment_inputs_outputs.jpg) | Experiment: each test message, the hand label and the AI's answer side by side |
| [`02_experiment_scores_latency.jpg`](screenshots/02_experiment_scores_latency.jpg) | The six rule-based scores per message (red = failed, e.g. row 4: invented slot) and latency |
| [`03_experiment_tokens_cost.jpg`](screenshots/03_experiment_tokens_cost.jpg) | Tokens and cost per message and in total ($0.0083 for 25) |
| [`04_trace_input_latency_tokens.jpg`](screenshots/04_trace_input_latency_tokens.jpg) | One trace: input (WhatsApp, Kreuzberg Golden Retriever), 3.58 s, 3.52K tokens |
| [`05_trace_output_slots_upsell.jpg`](screenshots/05_trace_output_slots_upsell.jpg) | Same trace, output: German draft, salon BER-KB, two real slots, de-shedding upsell |
| [`06_llm_call_token_usage.jpg`](screenshots/06_llm_call_token_usage.jpg) | The gpt-4o-mini call inside the trace: 3,349 input + 171 output tokens |

### It ran ≠ it's right: what went wrong
| Message | What happened | Caught by a check? |
|---|---|---|
| Yorkies, Steglitz | Proposed **BER-ST 2026-12-01 16:30**, which is not in the calendar | ✅ `slots_real` |
| Friedrichshain request | Draft said "no free slots", but BER-FH has Tue 09:00 and 16:30 | ❌ no check for "no slots" claims |
| Cancel for Coco | Draft said the appointment "has been canceled", breaking the rule *never confirm* | ❌ no check for confirmation wording |
| Charlottenburg, Hamburg puppy, Köln poodle | No slot offered although free slots exist | ✅ `slots_offered` |
| Bernese (no confirmation email), Hamburg puppy, anxious dog, skin rash | Wrong category (e.g. complaint instead of other) | ✅ `category_correct` |
| Bernese, Rauhaardackel, Schulz, Luna | Sent to a person although not needed (over-cautious) | ✅ `needs_human_correct` |

Over-flagging is the safe kind of error (a person looks at it), but it costs front-desk time. Invented or hidden slots are the costly kind, because a customer gets a wrong answer.

### Fixes for Round 2
1. **Pre-filter slots in code**: send the model only the slots for the salon (and week) the customer asked about, instead of all 100. Fewer options = fewer invented ones and fewer "no slots" mistakes.
2. **Two new rule checks**: (a) the draft must not say "booked / confirmed / canceled / gebucht / storniert"; (b) if the draft says "no free slots", the calendar must really have none at that salon.
3. **Sharper category definitions** in the prompt (e.g. "missing confirmation" = other, health or behaviour question = breed_coat_question), then re-run the same 25 messages and compare experiments side by side in LangSmith.

Pilot target (see `cost_estimation/timeline_estimate.md`): ≥ 85% correct category and **0 invented prices or slots** on 200 real messages. Today: 84% and 1 invented slot, so the prototype is close but not yet ready, and the checks found the problem before any customer did.
