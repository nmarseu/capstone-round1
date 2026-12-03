# Use case definition: the Fellwerk AI operations layer

## 1. The company
**Fellwerk** (invented, but modelled on a business Nicolo is considering): a chain of **10 dog-grooming salons**, head office in **Berlin** (5 Berlin salons + Potsdam, Hamburg, Leipzig, Munich, Cologne), **~55 people**, ≈ €1.79 M revenue, ≈ 28,000 grooms a year. Size class: **Medium (50–250)**. Client: **Chleo, CEO**, who sees AI as "a black box".

## 2. The business problem
Fellwerk does not lack demand (Berlin has 18% more registered dogs than in 2019). It lacks **capacity**: groomers are scarce, and the capacity it has leaks in three places (12 months of synthetic booking data, built from public sector figures; see [`research/sector_research.md`](research/sector_research.md)):

| Leak | Evidence | Cost |
|---|---|---|
| **Booked slots stay empty** | 12.7% of slots lost to no-shows (8.1%) and late cancellations (4.5%); reminders sent by hand for only 36% of bookings; 37% of customers not back within 12 weeks | ≈ €260,000/year |
| **Bookings never happen** | 49,317 messages/year, 22% after closing time, median written reply 1.7 h, 3,313 missed after-hours calls; slow replies book 25% vs 42% for fast ones | ≈ 4,100 staff hours/year + lost bookings |
| **Groomer hours in the wrong place** | Saturdays 96% booked (23% of salon-days overbooked), Tue/Wed 76% (27% of salon-days under 70%) | Customers turned away on Saturdays, idle hours on Tuesdays |

## 3. The use case: one AI operations layer, three modules
One shared set-up (customer channels → **n8n** → **OpenAI gpt-4o-mini** for language, **rules and a simple model** for decisions → booking calendar / Google Sheet; every AI call traced in **LangSmith**). Built once, used by three modules:

| Module | What it does | Who uses it | Human in the loop | Value / year (est.) |
|---|---|---|---|---|
| **M2 24/7 booking assistant** ⭐ | Reads every message (WhatsApp, Instagram, email, web form), finds category, dog and salon, **proposes real free slots** and one fitting add-on, drafts the reply in German or English | Front desk | Front desk sends every draft and books; complaints, health and anything flagged go to a manager | €91k |
| **M1 Fill every slot** | No-show risk score → extra reminder for risky bookings; **cancellation → waitlist offer**; **rebooking reminder 4 weeks after a visit** | Front desk, managers | Score only adds help, never refuses or charges; reminders need consent; front desk sends | €111k |
| **M3 Smart staffing** | Weekly plan that moves the same paid groomer hours to the days customers book; **rota suggestion by name** from contract days and declared skills; flexible customers steered to quiet days | Salon managers | Managers build the real rota; no performance data | €36k |

**Total ≈ €238k/year at full run** vs ≈ €15.8k/year running cost and €32.6k build ([`roi_risk_assessment.md`](roi_risk_assessment.md)).

### Why AI, and where not
- **AI (LLM) where language is messy:** understanding "Bella braucht wieder einen Schnitt, egal welcher Tag" and writing a friendly reply in the customer's language.
- **Rules and code where it must be exact:** prices, free slots, quiet-day ranking, waitlist matching, staffing plan, rota and reminders are deterministic and checked. The AI never decides a price, a slot or a shift on its own, and every answer is checked against the real price list and calendar.
- **A simple, explainable model** for no-show risk (logistic regression with visible weights), so Chleo can see why a booking is "risky".

## 4. Users and their jobs
| User | Job today | With the layer |
|---|---|---|
| Customer (dog owner) | Writes in the evening, waits until the next day | Gets real slots and a clear answer; can book on the landing page 24/7 |
| Front desk (14 people) | Answers ≈ 49k messages by hand, phones no-shows | Reviews and sends drafts; sends reminders and waitlist offers that are already written |
| Salon manager (10) | Builds the rota from experience; Saturdays overflow | Gets a Monday plan + rota suggestion + flags for a floater; alerted for complaints and health questions |
| Groomers (38 in the employee list) | Saturday stress, quiet Tuesdays | Hours follow demand; no monitoring |
| Chleo (CEO) | No numbers on where capacity leaks | Dashboard with the three leaks and the plan's effect |

## 5. Scope of the MVP (built in Round 2)
**In:** one n8n workflow with three triggers, running on the bootcamp n8n with a real Google Sheet and Gmail:
- **Booking (webhook):** M2 drafts + M3 quiet-day-first + M1 cancellation → waitlist offer + vet rule + error paths.
- **Every Monday 7:00:** M3 staffing plan and rota by name.
- **Every day 8:00:** M1 rebooking reminders from the dog database.
- **Booking landing page** (GitHub Pages) posting to the same webhook.
- **LangSmith test:** 30 hand-labelled messages, 11 rule-based checks.
- **Tableau dashboard** for Chleo.

**Out (pilot or later):** real booking-tool API, WhatsApp Business API, sending messages automatically, the no-show score inside n8n (exists as a Python model), a learned demand forecast, real customer data.

Details: [`mvp_documentation.md`](mvp_documentation.md). Starting point: [`poc_documentation.md`](poc_documentation.md).

## 6. Success criteria
| Module | KPI | Today (synthetic) | Target | MVP result |
|---|---|---|---|---|
| M2 | Correct category | – | ≥ 85% | **93%** on 30 test messages |
| M2 | Invented prices or slots | – | **0** | **0** |
| M2 | Median first reply | 1.7 h | < 5 min, 24/7 | ≈ 14 s to a draft (pilot set-up) |
| M2 | Drafts sent with small or no edits | – | ≥ 80% | measured in the pilot |
| M1 | Lost slots | 12.7% | < 9% | measured in the pilot |
| M1 | Lapsed customers who return | – | 10% | 36 reminder drafts on 1 Dec |
| M3 | Overbooked salon-days | 23% | < 10% | plan moves −24 h Wed, −13 h Tue, +32 h Sat per week |
| M3 | Salon-days under 70% busy | 27% | < 15% | as above |

## 7. Constraints
- **People decide:** nothing the AI writes is sent or published automatically in the pilot. The one automatic step is code, not AI: a slot the customer picks themselves on the booking page is entered in the schedule (and freed again on cancellation).
- **EU AI Act:** M2 is limited risk (disclosure, Art. 50); everything else minimal; the rota stays out of high-risk by design ([`eu_ai_act_compliance.md`](eu_ai_act_compliance.md)).
- **GDPR:** only message text goes to the AI; consent for reminders; works council informed before M3 ([`gdpr_documentation.md`](gdpr_documentation.md)).
- **Budget and team:** one freelancer (≈ 35 days) + the ops lead; no IT department.

## 8. Beyond grooming: the same layer for other appointment businesses
The layer is not specific to dogs. Its three jobs (answer booking requests 24/7 with real free slots, refill empty slots, put staff hours where customers book) fit any business that sells **time slots with scarce skilled staff**:

| Business | Same problem | What changes |
|---|---|---|
| **Barber shops, hair and beauty salons** | No-shows, Saturday peaks, messages while hands are busy | Price list and services; no vet rule, but allergy and skin questions go to a person |
| **Massage and wellness studios** | Late cancellations, quiet weekday mornings, therapists with different skills | Skills (e.g. sports massage, pregnancy massage) instead of "large dogs" |
| **Physiotherapy and similar practices** | Waitlists, rebooking after a series of sessions | Health data (Art. 9 GDPR) makes compliance stricter: needs its own DPIA |
| **Car workshops, bike repair, tattoo studios** | Bookings by message, jobs of different lengths, specialist staff | Slot length depends on the job |

What stays the same: the n8n workflow, the "AI writes, code checks, a person sends" rule, the quiet-day-first ranking, waitlist offers, reminders and the rota rule. What changes is mostly data: price list, services, skills and the business-specific escalation rules. For Fellwerk this is an **option, not part of the business case**: the numbers in [`roi_risk_assessment.md`](roi_risk_assessment.md) count only the 10 grooming salons.
