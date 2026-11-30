# Fellwerk: an AI operations layer for a dog grooming chain (Capstone Round 1)

Ironhack AI Consulting bootcamp capstone, Round 1. Client: **Chleo**, CEO, who thinks AI is "a black box".

**Company (invented):** Fellwerk, a chain of **10 dog grooming salons** with head office in **Berlin** (5 Berlin salons + Potsdam, Hamburg, Leipzig, Munich, Cologne). **~55 people → Medium (50–250).**

**Problem:** demand is growing (Berlin has 18% more registered dogs than in 2019), but groomers are scarce and Fellwerk's capacity leaks away in three places:
- **Empty slots:** 12.7% of booked slots lost to no-shows and late cancellations, **≈ €260k a year**; 37% of customers don't come back within 12 weeks.
- **Bookings that never happen:** 49,000 messages a year, **22% arrive when salons are closed**, written replies take 1.7 h.
- **Groomer hours in the wrong place:** Saturdays **96%** booked (customers turned away), Tuesdays/Wednesdays **76%**.

**Proposal: one AI operations layer with three modules.** People approve every decision.
| Module | What it does | Value (est.) |
|---|---|---|
| **M1 Fill every slot** | Explainable no-show risk score → smart reminders with one-tap confirm → waitlist fill → win-back of lapsed customers | ≈ €111k/yr |
| **M2 24/7 booking assistant** ⭐ *Round 1 POC* | On WhatsApp/Instagram/email: understands the request, proposes **real free slots** from the calendar and one fitting add-on, drafts the reply; front desk confirms | ≈ €91k/yr |
| **M3 Smart staffing** | Demand forecast per salon and weekday → suggested groomer shifts; managers decide | ≈ €36k/yr |

Total ≈ €238k/year at full run vs ≈ €16k/year running cost (build ≈ €33k). See [`cost_estimation/`](cost_estimation/).

**Dashboard for Chleo, live on Tableau Public:** https://public.tableau.com/app/profile/nicolo7730/viz/dashboard_17960523351470/FellwerkforChleo

![Dashboard in Tableau Public](dashboard/screenshots/tableau_real_opened.png)

## Where to find each part
| # | Deliverable | File |
|---|---|---|
| 1 | Sector research: sector, size, problem with numbers and sources | [`research/sector_research.md`](research/sector_research.md) |
| 1 | Data, labelled real / synthetic / estimate | [`data/`](data/) (see table below) |
| 2 | Opportunities & risks | [`research/opportunities_risks.md`](research/opportunities_risks.md) |
| 3 | 3 use cases (= the 3 modules) + why they fit a medium company | [`research/use_cases.md`](research/use_cases.md) |
| 3 | No-show risk model (M1), explainable, tested on held-out months | [`scripts/no_show_model.py`](scripts/no_show_model.py), [`models/no_show_model_report.md`](models/no_show_model_report.md) |
| 4 | Tableau dashboard (6 KPIs + 6 charts for Chleo), **[live on Tableau Public](https://public.tableau.com/app/profile/nicolo7730/viz/dashboard_17960523351470/FellwerkforChleo)** | [`dashboard/dashboard.twbx`](dashboard/dashboard.twbx), [real screenshot](dashboard/screenshots/tableau_real_opened.png) |
| 4 | Dashboard documentation | [`dashboard/dashboard_documentation.md`](dashboard/dashboard_documentation.md) |
| 5 | n8n workflow (M2 booking assistant), **run on the bootcamp n8n on 30 Nov** ([screenshot](n8n/screenshots/01_bootcamp_n8n_run_green.png)) | [`n8n/workflow.json`](n8n/workflow.json) (production), [`n8n/workflow_demo.json`](n8n/workflow_demo.json) (runs with only an OpenAI credential) |
| 5 | Workflow documentation (every node) | [`n8n/workflow_documentation.md`](n8n/workflow_documentation.md) |
| 6 | LangSmith test dataset (25 labelled messages), eval script with 6 rule-based checks, traces | [`langsmith/`](langsmith/) |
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
| `data/synthetic/appointments.csv` | 32,215 appointments (Dec 2025–Nov 2026) | synthetic |
| `data/synthetic/free_slots.csv` | Free calendar slots 1–5 Dec 2026 (booking assistant demo) | synthetic |
| `data/synthetic/no_show_risk_test.csv` | Test-month bookings with risk score | synthetic + model output |
| `data/synthetic/inbound_messages.csv` | 49,317 customer messages/calls | synthetic |
| `data/synthetic/enquiry_test_set.csv` | 25 hand-written, hand-labelled customer messages | synthetic |

No real customer or company data is used. Synthetic data is reproducible (`scripts/generate_synthetic_data.py`, fixed seed) and every assumption is a named constant there.

## Run it
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                      # add your own keys, never commit .env

python scripts/generate_synthetic_data.py # rebuild data/synthetic/
python scripts/no_show_model.py           # M1 risk model + report
python scripts/build_dashboard_data.py    # rebuild dashboard/dashboard_data.csv
python scripts/build_tableau_workbook.py  # rebuild dashboard/dashboard.twbx
python scripts/build_n8n_workflow.py      # rebuild n8n/workflow.json (same prompt as below)
python scripts/enquiry_assistant.py       # one test call to the booking assistant
python langsmith/run_langsmith_eval.py    # 25-message test, traced in LangSmith
```

## Principles
- **AI does the admin and suggests, people decide.** No auto-booking in the pilot, no deposits or prices based on a risk score, no automatic rota changes, no health advice.
- **Transparent:** the risk model shows its weights; every AI call is traced (input, output, time, cost) and checked by simple rules (real prices, real slots), not by another AI.
- **"Prepared", not "fully compliant":** GDPR (DPA, DPIA, 90-day retention) and EU AI Act (minimal risk, transparency, Art. 4 AI literacy) are planned for the pilot.

*Built by Nicolo, who is also evaluating opening a grooming business in Berlin.*
