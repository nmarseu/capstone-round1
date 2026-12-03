# Use cases: one AI operations layer, three modules

Fellwerk doesn't have a demand problem. Berlin alone has 18% more dogs than five years ago (real data). It has a **capacity problem**: groomers are scarce, and the capacity it has leaks away in three places.

| Leak | Today (synthetic data, 10 salons, 12 months) | Module that fixes it |
|---|---|---|
| Booked slots that stay empty | **12.7%** of slots lost to no-shows (8.1%) and late cancellations (4.5%) = **≈ €260,000/year**; **2,737 customers (37%)** haven't come back in 12+ weeks | **M1 Fill every slot** |
| Bookings that never happen | 49,317 messages/year, **22% arrive when salons are closed**, median written reply **1.7 h**, 3,313 missed after-hours calls; slow replies book 25% vs 42% for fast ones | **M2 24/7 booking assistant** ⭐ POC |
| Groomer time in the wrong place | Saturdays **96%** booked (23% of salon-days overbooked, customers turned away) while Tue/Wed sit at **76%** (27% of salon-days under 70%) | **M3 Smart staffing** |

The three modules share one set-up (WhatsApp/email/web → n8n → AI → booking calendar, every call traced in LangSmith), so Fellwerk builds the plumbing once. Together they form the **Fellwerk AI operations layer**.

---

## M1 Fill every slot (biggest € lever)

| | |
|---|---|
| **Problem** | ≈ €260k/year lost to empty slots; reminders sent by hand for only 36% of bookings; 37% of customers lapse |
| **What the AI does** | **(a) No-show risk score** for every booking: an explainable logistic regression (new customer, lead time, channel, past no-shows, reminder). In the test months the 20% riskiest bookings no-show **13.5%** vs **6.2%** for the safest half ([model report](../models/no_show_model_report.md)). **(b) Smart reminders:** high-risk bookings get an extra reminder with one-tap confirm; the message is written by the LLM in the customer's language with the dog's name and service. **(c) Waitlist fill:** no confirmation by 18:00 the day before → the slot is offered to the waitlist / customers due for their next cut. **(d) Win-back:** customers not seen for 12+ weeks get a personal "Bruno is due for a cut" message |
| **Human in the loop** | Salon manager sees the risk list and can override; no customer is refused or charged because of a score; opt-in for WhatsApp/SMS (UWG §7, GDPR) |
| **Success** | Lost slots 12.7% → **< 9%**; 10% of lapsed customers return |
| **Value (estimate)** | ≈ **€111k/year**: €76k fewer lost slots + €35k win-back (calculation in [`cost_analysis.md`](../cost_estimation/cost_analysis.md#4-value-per-module-per-year-at-full-run)) |

## M2 24/7 booking assistant on WhatsApp, Instagram, email ⭐ (Round 1 POC)

| | |
|---|---|
| **Problem** | 82% of messages are routine (booking, price, free slot?, reschedule); ≈ 4,100 staff hours/year; customers who write at 21:00 get an answer the next day, or book elsewhere |
| **What the AI does** | Reads every message, understands the request (7 categories, breed, dog size, salon), **looks up real free slots in the booking calendar**, proposes up to 3 of them, suggests **one fitting add-on** (e.g. de-shedding for a Golden Retriever: a natural upsell, never pushy) and drafts the reply in German or English with real prices |
| **Human in the loop** | **Pilot:** the AI proposes, the front desk confirms and books with one click. **After the pilot,** if the success criteria hold, simple bookings (known customer, free slot, no flags) are confirmed automatically, and the customer is told they are talking to an AI (AI Act Art. 50). Complaints, health questions, matted coats, anxious dogs and any invented price/slot always go to a person |
| **Round 2: helps M1 and M3 too** | **Staffing (M3):** free slots are ranked by how busy that weekday is; a flexible customer ("egal welcher Tag", "any day next week") gets Tue/Wed first and Saturday last, so Saturday stays for people who can only come then. The requested weekday is logged as a demand signal for the staffing forecast. **Waitlist (M1):** "cancel tomorrow's 9am" frees that slot and drafts an offer for the first matching waitlist customer, so the fastest replies also refill the most slots. **Vet rule:** a vet is mentioned only for skin, wounds or illness; matted, anxious and first-time dogs are groomer work |
| **Built as** | One n8n workflow for the whole layer (`n8n/workflow.json`) + LangSmith test of 30 hand-labelled messages with 11 rule-based checks (`langsmith/`) |
| **Success** | ≥ 85% correct category; **0 invented prices or slots**; ≥ 80% of drafts sent with small or no edits; median first reply < 5 min (24/7) |
| **Value (estimate)** | ≈ **€91k/year**: €48k staff time + €18k more bookings + €25k add-ons (calculation in [`cost_analysis.md`](../cost_estimation/cost_analysis.md#4-value-per-module-per-year-at-full-run)) |

## M3 Smart staffing (attacks the groomer shortage)

| | |
|---|---|
| **Problem** | Groomers are the scarcest resource (no state-recognised training, median pay ≈ €34k), yet their hours don't follow demand: Saturdays overflow, Tuesdays idle |
| **Built in Round 2** | [`scripts/staffing_plan.py`](../scripts/staffing_plan.py) and the weekly branch of the n8n workflow (every Monday 7:00): last 8 weeks of bookings per salon and weekday → **same paid hours, moved to the days customers book** (whole hours, at least one groomer a day, at most tables × 10 h for a long Saturday) → e.g. *Prenzlauer Berg: 5 h Wed → Sat*; flags when a salon needs a floater groomer → saved to the `staffing_plan` tab and emailed to the managers. All salons together: **−24 h Wed, −13 h Tue, +32 h Sat** per week |
| **What the AI does (later)** | **Demand forecast** per salon, weekday and week (bookings, season, holidays, waitlist length) → **suggested shift plan** for the 34 groomers (many part-time), e.g. move 4 h from Tuesday to Saturday in Prenzlauer Berg; flags weeks where a salon needs a floater groomer from a neighbouring salon |
| **Human in the loop** | Salon managers build the final rota; the AI only suggests. Works council (Betriebsrat) rules and working-time law stay with people. No individual performance scoring |
| **Success** | Overbooked days 23% → < 10%; days under 70% busy 27% → < 15% |
| **Value (estimate)** | ≈ **€36k/year**: +2% grooms in the same paid hours (calculation in [`cost_analysis.md`](../cost_estimation/cost_analysis.md#4-value-per-module-per-year-at-full-run)) |

---

## Why this fits a 10-salon, ~55-person company
- **Small tools, one platform:** n8n + WhatsApp Business + Google Sheets/booking calendar + OpenAI. No ERP project, no IT department; one freelancer plus the ops lead.
- **Cheap to run:** AI calls cost a few hundred euros a year; people's time is the real cost (`cost_analysis.md`).
- **Explainable:** a simple risk model with visible weights, rule-based checks on every AI answer, and every call traced in LangSmith, so Chleo can see that it is not a black box.
- **People decide:** managers own rotas, front desk owns bookings in the pilot, groomers own the dogs.

**One set of numbers:** the values above are the ones calculated in [`cost_analysis.md`](../cost_estimation/cost_analysis.md) and used in the README (total ≈ €238k/year). The Round 2 cross-module features are counted once, inside M1 and M3's existing value, not added on top.

## Order
**M2 first** (fastest to build, the channel the other modules talk through, POC already working), **M1 second** (needs M2's WhatsApp channel for reminders and waitlist offers; biggest money), **M3 third** (needs a few months of clean booking data from M1/M2).
