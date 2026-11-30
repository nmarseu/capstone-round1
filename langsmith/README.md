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
cp .env.example .env   # add OPENAI_API_KEY and LANGSMITH_API_KEY
python langsmith/run_langsmith_eval.py
```
Then open smith.langchain.com → project `fellwerk-capstone` → each trace shows input, output, latency, tokens and cost. The experiment page shows the six scores across all 25 messages.

## Results
See `results_summary.csv` and `screenshots/` after the run. The measured cost and time per message feed `cost_estimation/cost_analysis.md`.
