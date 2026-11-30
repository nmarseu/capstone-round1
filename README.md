# Fellwerk: AI for a dog grooming chain (Capstone Round 1)

Ironhack AI Consulting bootcamp capstone, Round 1. Client: **Chleo**, CEO, who thinks AI is "a black box".

**Company (invented):** Fellwerk, a chain of **10 dog grooming salons** with head office in **Berlin** (5 Berlin salons + Potsdam, Hamburg, Leipzig, Munich, Cologne). **~55 people → Medium (50–250).**

**Problem:** groomers are scarce, yet salon staff spend **≈ 4,100 hours a year** answering **≈ 49,000 customer messages**, 82% of them the same routine questions. Replies take **1.7 hours** (median), 22% of messages arrive when the salon is closed, and **12% of booked slots are lost** to no-shows and late cancellations (≈ €253k/year).

**Proposed AI (UC1, built as POC):** an assistant that **sorts every incoming message and drafts a reply** in German or English from the real price list. **A person reviews and sends every reply.** Complaints and health questions go straight to the salon manager.

![Dashboard preview](dashboard/screenshots/dashboard_preview.png)

## Where to find each part
| # | Deliverable | File |
|---|---|---|
| 1 | Sector research: sector, size, problem with numbers and sources | [`research/sector_research.md`](research/sector_research.md) |
| 1 | Data, labelled real / synthetic / estimate | [`data/`](data/) (see table below) |
| 2 | Opportunities & risks | [`research/opportunities_risks.md`](research/opportunities_risks.md) |
| 3 | 3 use cases + why they fit a medium company | [`research/use_cases.md`](research/use_cases.md) |
| 4 | Tableau dashboard (7 metrics for Chleo) | [`dashboard/dashboard.twbx`](dashboard/dashboard.twbx), preview [`dashboard/screenshots/`](dashboard/screenshots/) |
| 4 | Dashboard documentation | [`dashboard/dashboard_documentation.md`](dashboard/dashboard_documentation.md) |
| 5 | n8n workflow (UC1) | [`n8n/workflow.json`](n8n/workflow.json) |
| 5 | Workflow documentation (every node) | [`n8n/workflow_documentation.md`](n8n/workflow_documentation.md) |
| 6 | LangSmith test dataset, eval script, traces | [`langsmith/`](langsmith/) |
| 7 | Cost estimate with sources | [`cost_estimation/cost_analysis.md`](cost_estimation/cost_analysis.md) |
| 7 | Timeline: prototype, pilot, rollout | [`cost_estimation/timeline_estimate.md`](cost_estimation/timeline_estimate.md) |
| 8 | Round 1 decision (after feedback) | [`feedback/`](feedback/) |

## Data
| File | Content | Label |
|---|---|---|
| `data/raw/germany_pet_market_2025.csv` | German pet market, dogs, groomer salaries, prices, no-show and booking surveys, with source URL per row | **real** |
| `data/raw/berlin_registered_dogs.csv` | Registered dogs in Berlin 2019–2023 | **real** |
| `data/synthetic/salons.csv` | The 10 salons | synthetic |
| `data/synthetic/price_list.csv` | Services × dog size: price and duration | **estimate** |
| `data/synthetic/appointments.csv` | 32,108 appointments (Dec 2025–Nov 2026) | synthetic |
| `data/synthetic/inbound_messages.csv` | 49,247 customer messages/calls | synthetic |
| `data/synthetic/enquiry_test_set.csv` | 25 hand-written, hand-labelled customer messages | synthetic |

No real customer or company data is used. Synthetic data is reproducible (`scripts/generate_synthetic_data.py`, fixed seed) and every assumption is a named constant there.

## Run it
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                      # add your own keys, never commit .env

python scripts/generate_synthetic_data.py # rebuild data/synthetic/
python scripts/build_dashboard_data.py    # rebuild dashboard/dashboard_data.csv
python scripts/build_tableau_workbook.py  # rebuild dashboard/dashboard.twbx
python scripts/build_n8n_workflow.py      # rebuild n8n/workflow.json (same prompt as below)
python scripts/enquiry_assistant.py       # one test call to the AI step
python langsmith/run_langsmith_eval.py    # 25-message test, traced in LangSmith
```

## Principles
- **AI does the admin, people decide.** No automatic booking, sending, pricing or health advice.
- **Transparent:** every AI call is traced (input, output, time, cost) and checked by simple rules, not by another AI.
- **"Prepared", not "fully compliant":** GDPR (DPA, DPIA, 90-day retention) and EU AI Act (minimal risk, transparency, Art. 4 AI literacy) are planned for the pilot.

*Built by Nicolo, who is also evaluating opening a grooming business in Berlin.*
