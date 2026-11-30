# LangSmith monitoring sample

Goal: show Chleo that the AI is **not a black box**. Every request, every answer, every second and every cent is visible.

## What is here
| File | What |
|---|---|
| `test_dataset.jsonl` | 25 synthetic customer messages (German + English) with the **correct answer** written by hand: category, breed, size, salon, language, needs_human, and whether a slot should be offered. Same as `data/synthetic/enquiry_test_set.csv` |
| `run_langsmith_eval.py` | Uploads the dataset to LangSmith, runs every message through the **booking assistant** (Module 2, `scripts/enquiry_assistant.py`, same prompt as the n8n workflow, with the free slots from `data/synthetic/free_slots.csv`) and scores the answers |
| `results_summary.csv` | Written by the script: one row per message with output, scores, latency |
| `screenshots/` | Trace screenshots from LangSmith: input, output, time, tokens, cost |

## How the answers are scored
Simple rules, **no AI grading AI** (lesson from the last cohort):
- `category_correct`: category equals the hand label
- `needs_human_correct`: the "send to a person" flag equals the hand label (complaints, health issues, matted coats, anxious dogs must be flagged)
- `salon_correct`: right salon when the customer named one
- `no_price_invented`: every € amount in the draft is on the real price list
- `slots_real`: every proposed slot exists in the booking calendar (no invented times)
- `slots_offered`: when the customer asked for a slot at a known salon, at least one slot at that salon is offered

The test set is kept aside: it is **not** used to tune the prompt.

## Run it
```bash
pip install -r requirements.txt
cp .env.example .env   # add OPENAI_API_KEY and LANGSMITH_API_KEY (EU account: set LANGSMITH_ENDPOINT to the EU URL)
python langsmith/run_langsmith_eval.py
```
Then open smith.langchain.com (or eu.smith.langchain.com for EU accounts) → project `fellwerk-capstone` → each trace shows input, output, latency, tokens and cost. The experiment page shows the six scores across all 25 messages.

## Results (run on 30 Nov 2026, gpt-4o-mini, 25 messages)
Full rows: [`results_summary.csv`](results_summary.csv). Experiment prefix `fellwerk-gpt-4o-mini`.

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
