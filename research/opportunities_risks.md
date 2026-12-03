# Opportunities and risks

How an AI operations layer can help Fellwerk, and where it could hurt. Rule behind all of it: **AI handles the admin and the planning suggestions, people make every decision about customers, staff and dogs.**

## Opportunity and risk map

| # | Opportunity | Module | Evidence (`sector_research.md`) | Risk | How we contain it |
|---|---|---|---|---|---|
| 1 | **Refill empty slots** before they are lost | M1 | 12.7% of slots lost, ≈ €260k/year; high-risk bookings no-show 2× more than low-risk | Customers feel **profiled or punished** by a score | Score only triggers *more help* (extra reminder, confirm button), never refusal, deposits or higher prices; factors are visible; manager can override |
| 2 | **Win back lapsed customers** | M1 | 2,737 customers (37%) not back for 12+ weeks | Messages feel like **spam**; sent without consent | Opt-in only (UWG §7, GDPR); max. 1 win-back message per quarter; one-tap opt-out |
| 3 | **Book 24/7**, also when the salon is closed | M2 | 22% of messages after hours; 3,313 missed calls; 71% of salon regulars skipped booking when hard to reach (Zenoti) | AI **invents a price, a free slot or a service** | Real price list and live free slots in the prompt; rule-based check of every € and every slot before anything is sent; pilot = staff confirm every booking |
| 4 | **Give staff their hours back** | M2 | ≈ 4,100 staff hours/year on messages | Staff stop checking and click "send" blindly | Weekly spot check of 20 conversations; LangSmith dashboard of edits; AI Act Art. 4 literacy training |
| 5 | **Sell the right add-on** | M2 | Double-coated breeds (Golden, Aussie, Samoyed) need de-shedding anyway | Pushy upselling damages trust | One optional sentence, only when it fits the breed; never in complaints or cancellations |
| 6 | **Put groomers where demand is** | M3 | Saturdays 96% booked vs Tue/Wed 76% | Staff feel **controlled by an algorithm**; rota changes hurt private lives | AI suggests, managers decide; fixed rules for notice periods; no individual performance data; involve staff early |
| 7 | **Trust through transparency** | all | Chleo calls AI "a black box" | Over-trust: "the AI said so" | Dashboard shows inputs and errors, not just outputs; we write "prepared", not "fully compliant" |

## Cross-cutting risks

| Area | Risk | Mitigation |
|---|---|---|
| **GDPR** | Messages and booking history are personal data; sent to an AI provider | DPA with OpenAI (EU data residency where available); only message text and booking facts sent, no phone numbers; 90-day retention for messages; short DPIA before the pilot; customers can ask for deletion |
| **EU AI Act** | Is any module high-risk? | No: no decisions on access to essential services, credit, employment selection or worker evaluation (M3 suggests rotas, it does not evaluate people). Result: minimal/limited risk → **transparency** (customers told when they chat with AI, Art. 50) + **AI literacy** (Art. 4) |
| **Technical** | OpenAI down, key missing, calendar out of sync | Fallback: message goes to the normal inbox unchanged; n8n error branch; slots re-read on every message |
| **Model quality** | No-show score trained on synthetic data (AUC 0.62) | Retrain on real Fellwerk bookings in the pilot; use the score only to rank who gets extra reminders |
| **Business** | Costs creep with volume | AI calls ≈ €0.0003 per message; monthly budget alert in OpenAI and LangSmith |
| **People** | Groomers fear being replaced | Message: "AI takes the phone and the planning chaos, not the scissors" |

## Beyond grooming
The same layer fits other businesses that sell time slots with scarce skilled staff: **barber shops and hair or beauty salons, massage and wellness studios, physiotherapy practices, car or bike workshops, tattoo studios**. They share the same three leaks (no-shows, slow replies, staff hours in the wrong place). Mostly the data changes (services, prices, skills, escalation rules); health-related businesses need stricter GDPR handling (Art. 9). Not counted in Fellwerk's business case. Details: [`use_case_definition.md`](../use_case_definition.md#8-beyond-grooming-the-same-layer-for-other-appointment-businesses).

## What we avoid on purpose
- **No deposits, blacklists or higher prices** based on the no-show score.
- **No dynamic pricing** by AI.
- **No health advice** about dogs: that is the vet's job.
- **No automatic rota changes** and no staff performance scoring.
- **No auto-confirmed bookings in the pilot**; only later, for simple cases, after the success criteria are met.
