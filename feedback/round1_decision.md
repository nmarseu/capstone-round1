# Round 1 decision: what we keep, what we change, and why

Round 1 feedback: **83 points + up to 7 pending** (research 18/20, dashboard 21/25, POC + LangSmith 22/25, cost and documentation 14/15, submission 8/15 + this file).

**Decision: we keep the use case.** Fellwerk (10 dog grooming salons, ~55 people) has a capacity problem, not a demand problem, and one AI operations layer with three modules (M1 fill every slot, M2 24/7 booking assistant, M3 smart staffing) plugs the three leaks. The feedback confirmed the story ("one of the clearest stories") and the test design ("the strongest test design"). It also showed that the modules should work together more. So in Round 2 the booking assistant does part of M1 and M3's job.

## What we keep
| What | Why |
|---|---|
| Company, sector, size, problem framing ("three leaks, three modules") | Clear, and every number is labelled real, synthetic or estimate |
| Rule-based checks, no AI grading AI | Called the strongest test design; we add checks instead of replacing them |
| Human in the loop: the AI drafts, a person confirms | Nothing is sent, booked or cancelled automatically in the pilot |
| Coral = problem, teal = fix on the dashboard | The story works in two minutes |
| Cost model, break-even and the "only half works" check | The calculation is shown; it is now the only source for module values |

## What we change
| # | Feedback | Change in Round 2 | Where |
|---|---|---|---|
| 1 | *"The booking assistant could help with staffing too"* (Sat 96% vs Tue 76%) | Free slots are ranked by how busy that weekday is in that salon. A flexible customer ("egal welcher Tag", "any day next week") gets Tue/Wed first and Saturday last. The requested weekday is logged as a demand signal for M3's forecast | `scripts/enquiry_assistant.py`, `n8n/workflow.json`, `data/synthetic/weekday_load.csv` |
| 2 | *"A cancellation is a free slot"* (Coco's 9am got a reply, nothing happened to the slot) | A cancellation with a time frees that slot and drafts an offer for the first matching waitlist customer (oldest first), saved to a `waitlist_offers` tab. The front desk confirms the cancellation, then sends the offer | same files + `data/synthetic/waitlist.csv` |
| 3 | *"The AI sends customers to the vet quite often"* (matted Samoyed, anxious rescue dog, first-time Dachshund) | New rule: mention a vet **only for skin, wounds or illness**. Matted, anxious and first-time dogs are groomer work: extra time, a calm short first visit. A rule check flags any vet mention without a health reason | prompt rule 5, check `vet_only_for_health` |
| 4 | Our own Round 1 "what went wrong" table | Slots are pre-filtered in code to the salon the customer named (10 slots instead of 100), sharper category definitions, and two new checks: the draft never says "booked/cancelled", and never says "no slots" when there are some | `langsmith/run_langsmith_eval.py` |
| 5 | Production version (Google Sheets + Gmail) not shown running | `workflow.json` imported on the bootcamp n8n, reading a real Google Sheet and sending the manager alert with Gmail; screenshots and the saved run in `n8n/` | `n8n/workflow_documentation.md` |
| 6 | Dashboard axis labels show "item" and "value"; no-show chart shows "6.200" | Readable axis titles, the "item" label hidden, bar labels from a text column ("6.2%", "EUR 58k") | `scripts/build_tableau_workbook.py`, `dashboard/` |
| 7 | Dashboard shows the problem but not the POC result | Two teal panels: check results of the 30-message test, and cost and speed per message | charts 7–8 |
| 8 | Module values differ between files (M1 €120k / M2 €70k in `use_cases.md` vs €111k / €91k elsewhere) | One set everywhere, from the cost file's calculation: **M1 €111k, M2 €91k, M3 €36k, total €238k**. The new cross-module features are counted once, inside M1 and M3, not added on top | `research/use_cases.md` |
| 9 | Real numbers from salon-owner calls; check the biggest risk (no booking-tool API) | 10-question call script and answer sheet, starting with "Which booking tool do you use, and can it export free slots?"; linked from the timeline's Plan B | `research/salon_owner_calls.md` |
| 10 | (Our own gap) M3 had no actual shift plan yet | Weekly staffing plan from our bookings: same paid hours moved to the days customers book, saved to the sheet and emailed every Monday; dashboard chart 9 | `scripts/staffing_plan.py`, n8n weekly branch |
| 11 | (Our own addition) Customers forget to come back (37% not back in 12+ weeks) | **Dog database + rebooking reminder:** four weeks after a visit the owner gets a draft reminder with two quiet-day slots (consent only, nothing booked yet). Counted inside M1's value | `scripts/rebooking_reminders.py`, n8n daily branch, `data/synthetic/dogs.csv` |
| 12 | (Our own addition) Messages with missing info should not get lost | **Error paths:** empty/unclear message, calendar down, OpenAI down, booking without salon or dog → `error_log` tab + manager alert | `n8n/code/error_log_row.js`, n8n |
| 13 | (Our own addition) Customers should be able to book online | **Landing page** with real free slots (quiet days marked) that posts to the same n8n assistant | `docs/index.html` |
| 14 | (Our own addition) Make staffing clearer, with names | **Employee table + rota by name** in the Monday run and email; dashboard heatmap (chart 10) and rota (chart 11) | `scripts/staffing_plan.py`, `data/synthetic/employees.csv` |

## What we don't change, and why
- **No automatic booking or sending**, even though the assistant is better now: the pilot exit criteria (≥ 85% correct category, 0 invented prices or slots on 200 real messages) come first.
- **No extra value added for the cross-module features.** Counting them again would double-count M1 and M3; the cost case stays conservative.
- **The test set is still synthetic.** The salon-owner calls are the next step to replace synthetic assumptions with real ones (labelled "interview, n = 5").

## Round 2 results
See [`langsmith/README.md`](../langsmith/README.md#round-2-results) for the before/after table, and [`n8n/workflow_documentation.md`](../n8n/workflow_documentation.md) for the production run.
