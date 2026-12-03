# Fellwerk: an AI operations layer for a dog grooming chain (Capstone)

Ironhack AI Consulting bootcamp capstone. Client: **Chleo**, CEO, who thinks AI is "a black box".

**Company (invented):** Fellwerk, a chain of **10 dog grooming salons** with head office in **Berlin** (5 Berlin salons + Potsdam, Hamburg, Leipzig, Munich, Cologne). **~55 people → Medium (50–250).**

**Problem:** demand is growing (Berlin has 18% more registered dogs than in 2019), but groomers are scarce and Fellwerk's capacity leaks away in three places:
- **Empty slots:** 12.7% of booked slots lost to no-shows and late cancellations, **≈ €260k a year**; 37% of customers don't come back within 12 weeks.
- **Bookings that never happen:** 49,000 messages a year, **22% arrive when salons are closed**, written replies take 1.7 h.
- **Groomer hours in the wrong place:** Saturdays **96%** booked (customers turned away), Tuesdays/Wednesdays **76%**.

**Proposal: one AI operations layer with three modules.** People approve every decision.
| Module | What it does | Value (est.) |
|---|---|---|
| **M1 Fill every slot** | Explainable no-show risk score → smart reminders with one-tap confirm → waitlist fill → win-back of lapsed customers | ≈ €111k/yr |
| **M2 24/7 booking assistant** ⭐ *POC* | On WhatsApp/Instagram/email: understands the request, proposes **real free slots** from the calendar and one fitting add-on, drafts the reply; front desk confirms. **Round 2:** also steers flexible customers to quiet Tue/Wed slots (helps M3) and turns cancellations into waitlist offers (helps M1) | ≈ €91k/yr |
| **M3 Smart staffing** | Demand forecast per salon and weekday → suggested groomer shifts; managers decide | ≈ €36k/yr |

These are the only module values used in the repo (calculation in [`cost_analysis.md`](cost_estimation/cost_analysis.md)). Total ≈ €238k/year at full run vs ≈ €16k/year running cost (build ≈ €33k). See [`cost_estimation/`](cost_estimation/).

**Dashboard for Chleo, live on Tableau Public:** https://public.tableau.com/app/profile/nicolo7730/viz/dashboard_17960523351470/FellwerkforChleo

![Dashboard in Tableau Public](dashboard/screenshots/tableau_real_opened.png)

## Round 2: what changed after the feedback
Full list with reasons: [`feedback/round1_decision.md`](feedback/round1_decision.md). In short, **we keep the use case** and:
- **One n8n workflow for booking + staffing + waitlist:** flexible customers get the quietest days first (Tue/Wed), a cancellation frees the slot and drafts a waitlist offer, a vet is mentioned only for skin, wounds or illness ([`n8n/`](n8n/workflow_documentation.md)).
- **Production version running** on the bootcamp n8n with Google Sheets + Gmail ([run record](n8n/workflow_documentation.md#tested-the-production-version-runs-round-2)).
- **LangSmith test: 30 messages, 11 rule-based checks.** Correct category 84% → **93%**, invented slots 1 → **0**, vet mentions without a health reason 3 → **0**, flexible customer gets a quiet day first **100%**, input tokens per message halved ([before/after](langsmith/README.md#round-2-results)).
- **M3 staffing plan from our bookings:** every Monday the workflow moves each salon's paid groomer hours to the days customers book (all salons: −24 h Wed, −13 h Tue, +32 h Sat), saves the plan to the sheet and emails it to the managers ([`scripts/staffing_plan.py`](scripts/staffing_plan.py)).
- **Rota by name:** the same Monday run turns the plan into who works which day, from a table of 38 fictional groomers (days per week, skills, day off); floater hours become an "open shift".
- **Dog database + rebooking reminders (M1):** 7,456 dogs; every morning the workflow drafts a reminder for dogs last groomed four weeks ago (with consent, nothing booked), with two quiet-day slots ([`scripts/rebooking_reminders.py`](scripts/rebooking_reminders.py)).
- **Error paths:** empty or unclear messages, an unreachable calendar, an OpenAI failure or a booking request without salon or dog go to an `error_log` tab and the manager, never lost.
- **Booking landing page:** [`docs/index.html`](docs/index.html): pick a salon, your dog and a real free slot; the form goes to the same n8n assistant.
- **Salon schedule:** a slot booked on the landing page goes into a `bookings` tab with the groomer's name (from the week's rota) and disappears from the free slots; a cancellation puts it back. 746 synthetic appointments fill the demo week ([`scripts/build_bookings.py`](scripts/build_bookings.py)).
- **Dashboard:** readable axis titles, "6.2%" instead of "6.200", two teal panels with the POC result, and three staffing charts: hours to move (9), a busy-day heatmap before vs with the plan (10) and the rota by name (11).
- **One set of module values** everywhere, and a [salon-owner call script](research/salon_owner_calls.md) that checks the biggest risk first (booking tool without a free-slot export).

## Round 2 deliverables
| Deliverable | File |
|---|---|
| Use case definition | [`use_case_definition.md`](use_case_definition.md) |
| POC (Round 1 booking assistant, improved) | [`poc_documentation.md`](poc_documentation.md) |
| MVP: install, run, results | [`mvp_documentation.md`](mvp_documentation.md), workflow [`n8n/workflow_appsscript.json`](n8n/workflow_appsscript.json) |
| MVP demo recording | [Fellwerk.mov (Google Drive)](https://drive.google.com/file/d/1U2npHeOqZjg_N6twNL_velkv19mAIy0v/view) |
| ROI and risk assessment | [`roi_risk_assessment.md`](roi_risk_assessment.md) |
| EU AI Act compliance | [`eu_ai_act_compliance.md`](eu_ai_act_compliance.md) |
| GDPR documentation | [`gdpr_documentation.md`](gdpr_documentation.md) |
| Strategic plan | [`strategic_plan.md`](strategic_plan.md) |
| Final presentation | [`presentation.pdf`](presentation.pdf) |

## Where to find each part
| # | Deliverable | File |
|---|---|---|
| 1 | Sector research: sector, size, problem with numbers and sources | [`research/sector_research.md`](research/sector_research.md) |
| 1 | Data, labelled real / synthetic / estimate | [`data/`](data/) (see table below) |
| 2 | Opportunities & risks | [`research/opportunities_risks.md`](research/opportunities_risks.md) |
| 3 | 3 use cases (= the 3 modules) + why they fit a medium company | [`research/use_cases.md`](research/use_cases.md) |
| 3 | Salon-owner call script (real numbers, booking-tool API risk) | [`research/salon_owner_calls.md`](research/salon_owner_calls.md) |
| 3 | No-show risk model (M1), explainable, tested on held-out months | [`scripts/no_show_model.py`](scripts/no_show_model.py), [`models/no_show_model_report.md`](models/no_show_model_report.md) |
| 4 | Tableau dashboard (6 KPIs + 6 problem charts + 2 POC panels for Chleo), **[live on Tableau Public](https://public.tableau.com/app/profile/nicolo7730/viz/dashboard_17960523351470/FellwerkforChleo)** | [`dashboard/dashboard.twbx`](dashboard/dashboard.twbx), [real screenshot](dashboard/screenshots/tableau_real_opened.png) |
| 4 | Dashboard documentation | [`dashboard/dashboard_documentation.md`](dashboard/dashboard_documentation.md) |
| 5 | n8n workflow: booking assistant + staffing + waitlist in one flow, **production version (Google Sheets + Gmail) run on the bootcamp n8n** | [`n8n/workflow_appsscript.json`](n8n/workflow_appsscript.json) (production, **run on the bootcamp n8n on 1 Dec** with a real Google Sheet + Gmail, [run record](n8n/test_run_2026-12-01_production.json)), [`n8n/workflow.json`](n8n/workflow.json) (same flow with native Google nodes, for n8n with Google sign-in), [`n8n/workflow_demo.json`](n8n/workflow_demo.json) (only an OpenAI credential) |
| 5 | Workflow documentation (every node) | [`n8n/workflow_documentation.md`](n8n/workflow_documentation.md) |
| 6 | LangSmith test dataset (30 labelled messages), eval script with 11 rule-based checks, traces, Round 1 vs Round 2 | [`langsmith/`](langsmith/) |
| 7 | Cost estimate with sources | [`cost_estimation/cost_analysis.md`](cost_estimation/cost_analysis.md) |
| 7 | Timeline: prototype, pilot, rollout | [`cost_estimation/timeline_estimate.md`](cost_estimation/timeline_estimate.md) |
| 8 | Round 1 decision: keep / change / why | [`feedback/round1_decision.md`](feedback/round1_decision.md) |

## Data
| File | Content | Label |
|---|---|---|
| `data/raw/germany_pet_market_2025.csv` | German pet market, dogs, groomer salaries, prices, no-show and booking surveys, with source URL per row | **real** |
| `data/raw/berlin_registered_dogs.csv` | Registered dogs in Berlin 2019–2023 | **real** |
| `data/synthetic/salons.csv` | The 10 salons | synthetic |
| `data/synthetic/price_list.csv` | Services × dog size: price and duration | **estimate** |
| `data/synthetic/appointments.csv` | 32,215 appointments (Dec 2025–Nov 2026) | synthetic |
| `data/synthetic/free_slots.csv` | Free calendar slots 1–5 Dec 2026 (booking assistant demo) | synthetic |
| `data/synthetic/bookings.csv` | 746 existing appointments 1–5 Dec 2026 by salon, time and groomer (the schedule around the free slots; `scripts/build_bookings.py`) | synthetic |
| `data/synthetic/weekday_load.csv` | % of groomer time booked per salon and weekday (M3 signal for the assistant) | synthetic (from appointments) |
| `data/synthetic/waitlist.csv` | 40 customers waiting for an earlier slot (M1) | synthetic |
| `data/synthetic/recent_demand.csv`, `staffing_plan.csv` | Booked groomer hours per salon and weekday (last 8 weeks) and the suggested shift plan (M3) | synthetic + rule-based |
| `data/synthetic/employees.csv`, `rota.csv` | 38 fictional groomers (days per week, skills, day off) and the rota by name for the week of 7 Dec (M3) | synthetic + rule-based |
| `data/synthetic/dogs.csv` | 7,456 dogs, one per customer: name, owner, breed, salon, last visit, usual interval, consent, next booking (M1) | synthetic (from appointments) |
| `data/synthetic/reminders_2026-12-01.csv` | The 36 rebooking reminder drafts for 1 Dec 2026 (M1) | synthetic + rule-based |
| `data/synthetic/no_show_risk_test.csv` | Test-month bookings with risk score | synthetic + model output |
| `data/synthetic/inbound_messages.csv` | 49,317 customer messages/calls | synthetic |
| `data/synthetic/enquiry_test_set.csv` | 30 hand-written, hand-labelled customer messages | synthetic |

No real customer or company data is used. Synthetic data is reproducible (`scripts/generate_synthetic_data.py`, fixed seed) and every assumption is a named constant there.

## Run it
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                      # add your own keys, never commit .env

python scripts/generate_synthetic_data.py # rebuild data/synthetic/
python scripts/no_show_model.py           # M1 risk model + report
python scripts/build_m3_inputs.py         # weekday load + waitlist for the assistant
python scripts/build_dogs_and_staff.py    # dog database + fictional employees
python scripts/staffing_plan.py           # M3 weekly shift suggestion per salon + rota by name
python scripts/rebooking_reminders.py 2026-12-01  # M1 reminder drafts for one day
python scripts/build_landing_page.py      # docs/data.json for the booking landing page
python scripts/build_dashboard_data.py    # rebuild dashboard/dashboard_data.csv
python scripts/build_tableau_workbook.py  # rebuild dashboard/dashboard.twbx
python scripts/build_n8n_workflow.py      # rebuild n8n/workflow.json (same prompt as below)
python scripts/enquiry_assistant.py       # one test call to the booking assistant
python langsmith/run_langsmith_eval.py    # 30-message test, traced in LangSmith
```

## Principles
- **AI does the admin and suggests, people decide.** No auto-booking in the pilot, no deposits or prices based on a risk score, no automatic rota changes, no health advice.
- **Transparent:** the risk model shows its weights; every AI call is traced (input, output, time, cost) and checked by simple rules (real prices, real slots), not by another AI.
- **"Prepared", not "fully compliant":** GDPR (DPA, DPIA, 90-day retention) and EU AI Act (minimal risk, transparency, Art. 4 AI literacy) are planned for the pilot.

*Built by Nicolo, who is also evaluating opening a grooming business in Berlin.*
