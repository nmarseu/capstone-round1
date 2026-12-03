# POC documentation (Round 1)

**What the POC proved.** In Round 1 we built the riskiest part of the use case first: the **M2 24/7 booking assistant**. A customer message (German or English) goes to an n8n webhook; `gpt-4o-mini` reads it with the real price list and the free slots from the calendar, returns the category, dog, salon, up to 3 slots and one add-on, and drafts a reply. Code then checks every price and slot against the data, and the draft goes to the front desk, which sends it. Nothing is booked automatically.

**How we tested it.** 25 hand-labelled synthetic messages in LangSmith with 6 rule-based checks (not AI grading AI). Result on 30 Nov 2026: **84% correct category, 100% correct salon, 0 invented prices, 1 invented slot**, ≈ 3,350 input tokens and ≈ $0.0003 per message, ≈ 2 s per answer. The demo workflow ran green on the bootcamp n8n.

**Where it lives (kept unchanged as Round 1 material):**
- Workflow: [`n8n/workflow_demo.json`](n8n/workflow_demo.json), run record [`n8n/test_run_2026-11-30.json`](n8n/test_run_2026-11-30.json), screenshot [`n8n/screenshots/01_bootcamp_n8n_run_green.png`](n8n/screenshots/01_bootcamp_n8n_run_green.png).
- Python twin: [`scripts/enquiry_assistant.py`](scripts/enquiry_assistant.py).
- Test: [`langsmith/README.md`](langsmith/README.md#round-1-results-run-on-30-nov-2026-gpt-4o-mini-25-messages), [`langsmith/results_round1.csv`](langsmith/results_round1.csv), screenshots in [`langsmith/screenshots/`](langsmith/screenshots/).
- Also from Round 1: the M1 no-show model ([`models/`](models/)), the research ([`research/`](research/)), cost and timeline ([`cost_estimation/`](cost_estimation/)) and the Tableau dashboard ([`dashboard/`](dashboard/)).

**What we learned.** The model was good at language but needed help with facts: the one invented slot and the wrong categories came from sending all 100 slots and from vague category definitions. That is why the MVP lets code do the exact parts and the AI only the language.

**From POC to MVP.** The MVP ([`mvp_documentation.md`](mvp_documentation.md)) keeps the same assistant and checks, but grounds it better (only the named salon's slots, sharper categories: 93% correct, 0 invented slots) and grows it into one workflow for the whole operations layer, adding quiet-day-first slots and a weekly staffing plan and rota (M3), waitlist offers and rebooking reminders (M1), error paths, a booking landing page and a real Google Sheet with Gmail alerts.
