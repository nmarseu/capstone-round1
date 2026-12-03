# Strategic plan: rolling out the Fellwerk AI operations layer

**For:** Chleo (CEO) and the management team. **Horizon:** January 2027 – December 2028.
**Basis:** use case in [`use_case_definition.md`](use_case_definition.md), money and risks in [`roi_risk_assessment.md`](roi_risk_assessment.md), rules in [`eu_ai_act_compliance.md`](eu_ai_act_compliance.md) and [`gdpr_documentation.md`](gdpr_documentation.md), working MVP in [`mvp_documentation.md`](mvp_documentation.md).

## 1. Vision
**"Every groomer hour is used, and no customer waits for an answer."** AI takes the phone, the reminders and the planning chaos; people keep the scissors, the customer relationship and every decision. By the end of 2027 all 10 salons use one AI operations layer that fills empty slots (M1), answers booking requests 24/7 (M2) and moves groomer hours to the days customers book (M3).

## 2. Strategic goals and KPIs
| Goal | KPI | Today (synthetic) | End of 2027 | End of 2028 |
|---|---|---|---|---|
| Fill every slot | Lost slots (no-shows + late cancellations) | 12.7% | < 9% | < 8% |
| Win customers back | Lapsed customers (12+ weeks) who return | – | 10% | 15% |
| Answer 24/7 | Median first reply | 1.7 h | < 5 min | < 2 min |
| Free the front desk | Staff hours on messages | 4,100 h/yr | −50% | −60% |
| Hours where demand is | Overbooked salon-days / days under 70% | 23% / 27% | < 10% / < 15% | < 8% / < 12% |
| Quality and trust | Invented prices or slots; drafts sent with small or no edits | – | 0; ≥ 80% | 0; ≥ 90% |
| Money | Net value of the layer | – | +€62k (year 1) | +€222k/yr |

## 3. Roadmap
Built in the order **M2 → M1 → M3**: M2 is the channel the others talk through and already works as an MVP; M1 is the biggest money; M3 needs clean booking data and the works council. Each phase ends with a **go / no-go** by Chleo.

| Phase | When | What | Go / no-go criteria |
|---|---|---|---|
| **0. Prepare** | Jan 2027 (2 wks) | Salon-owner calls (booking tool, slot export); DPAs, short DPIA; WhatsApp Business API; 200 anonymised real messages; AI disclosure line in WhatsApp and email (landing page done) | DPAs signed, calendar readable, test set ready |
| **1. Harden M2** | Feb 2027 (2 wks) | MVP → production: EU-hosted n8n with authenticated Google access, live calendar, WhatsApp + web + email; LangSmith test on 200 real messages | ≥ 85% correct category, **0 invented prices or slots**, < 10 s |
| **2. Pilot M2** | Mar – Apr 2027 (8 wks) | Prenzlauer Berg (busiest) + Leipzig (smallest); front desk sends every draft; weekly spot check of 20 conversations | ≥ 80% drafts sent with small/no edits; median reply < 5 min; ≥ 70% daily use; no serious error |
| **3. Build + pilot M1** | Apr – Jun 2027 (10 wks) | Retrain no-show model on real bookings; extra reminders for risky bookings; waitlist offers and rebooking reminders (already in the MVP) live in the pilot salons | Lost slots < 9% in pilot salons; < 1% complaints about messages |
| **4. Roll out M2 + M1** | Jun – Jul 2027 (8 wks) | Remaining 8 salons in 3 waves; 3-h training per salon (AI Act Art. 4). Optional: auto-confirm simple bookings if KPIs held and the AI disclosure is in place | Same KPIs in every salon |
| **5. M3 Smart staffing** | Aug – Sep 2027 (8 wks) | Works council informed; Monday plan + rota suggestion (already in the MVP) as a **shadow plan** next to the managers' own rota, then used in 3 salons | Overbooked days < 10%, under-70% days < 15%; managers find it useful |
| **6. Run and improve** | from Oct 2027 | Monthly KPI review on the dashboard; quarterly model retrain; decide on a learned demand forecast for M3 | – |
| **7. Expand** | 2028 | Options, each with its own business case: new-salon location planning from demand data; groomer training planning; customer app; reuse the layer for other appointment businesses (barber shops, massage studios; see [`use_case_definition.md`](use_case_definition.md#8-beyond-grooming-the-same-layer-for-other-appointment-businesses)) | Year-2 value ≥ €150k |

### The first 90 days after "go" (mid-Jan → mid-Apr 2027)
| Weeks | Action | Owner |
|---|---|---|
| 1–2 | Calls with salon owners; pick the booking-tool connection; sign DPAs (OpenAI, Google, n8n, WhatsApp provider) | Ops lead |
| 1–2 | Privacy notice on the landing page; AI disclosure line in the WhatsApp greeting and email footer | Freelancer |
| 3–4 | Move the MVP to EU-hosted n8n with authenticated access; connect the calendar; run the 200-message test | Freelancer |
| 4 | Go / no-go for the pilot | Chleo |
| 5 | Train the 2 pilot salons (3 h each); front-desk one-page guide | Ops lead |
| 5–12 | Pilot M2; weekly spot check; collect edits to improve the prompt rules with the staff | Ops lead + front desk |
| 12 | Pilot review on the dashboard; go / no-go for rollout and M1 | Chleo |

## 4. Organisation and governance
| Role | Responsibility |
|---|---|
| **Chleo (CEO)** | Sponsor; go / no-go after each phase; signs the AI policy |
| **Ops lead (head office)** | **Owner of the AI layer:** KPIs, weekly spot checks, training, AI Act and GDPR checklists, incident handling |
| **Freelancer** | Build (≈ 35 days) and maintenance (1 day/month); keeps the workflow generator and documentation up to date |
| **Salon managers** | Own the rota and escalations; give feedback on drafts and plans |
| **Front desk** | Review and send drafts, reminders and waitlist offers |
| **Groomers + works council** | Consulted before M3; agree the red lines |
| **External DPO / lawyer** | DPIA, DPAs, review of the compliance files |

### AI policy (one page, signed by Chleo)
1. **AI drafts and suggests, people decide.** No booking, cancellation, message or rota goes out without a person until a phase gate allows a specific exception.
2. **Customers know.** Every first automated reply says it was prepared by an AI assistant (Art. 50).
3. **Facts come from data.** Prices, slots and shifts come from the price list, the calendar and contracts; every AI answer is checked against them.
4. **Red lines for staffing:** no groomer speed, dogs per hour, customer ratings, complaints, sick days or lateness as inputs; no automatic publishing of the rota. Any change to the inputs about employees needs a new AI Act check and the works council.
5. **Scores only help.** A no-show score may add a reminder; it never refuses, charges a deposit or changes a price.
6. **Everything is logged** (input, output, model, tokens, checks) and kept no longer than needed (90 days for messages).
7. **Changes are tested first:** a new model or prompt runs on the LangSmith test set before it goes live.

### Review rhythm
- **Weekly:** ops lead checks 20 conversations and the `error_log`.
- **Monthly:** KPI review with Chleo on the dashboard (lost slots, reply time, edits, staffing balance, cost).
- **Quarterly:** retrain the no-show model; re-run the test set; review the AI Act and GDPR files.
- **On change:** new module, new data about employees, new model → update the compliance files before go-live.

## 5. People and change
- **Message to staff:** "AI takes the phone and the planning chaos, not the scissors." No job is cut; freed front-desk time goes to customers in the salon and to selling add-ons.
- **Involve early:** front-desk staff help write the prompt rules in the pilot; managers shape the rota suggestion; groomers see what the rota uses.
- **Training (AI Act Art. 4):** 3 hours per salon: what the assistant can and cannot do, why it drafts and never sends, how to spot an invented slot or price, when to escalate. One-page guide at the desk.
- **Champions:** one front-desk "AI champion" per salon who collects feedback.
- **Measure acceptance:** daily use ≥ 70%, edits per draft, short staff survey after the pilot.

## 6. Budget
| | 2027 | 2028 |
|---|---|---|
| Build (freelancer 35 days, ops lead, training) | €32,600 | – |
| Running (tools, WhatsApp, AI calls, maintenance, spot checks) | €15,800 | €15,800 |
| Contingency (20% of build) | €6,500 | – |
| **Total budget** | **≈ €55,000** | **≈ €16,000** |
| Expected value | ≈ €110,000 | ≈ €238,000 |

Even at half the expected value the layer pays back in ≈ month 9 ([sensitivity](roi_risk_assessment.md#4-sensitivity)).

## 7. Build vs. buy
| Option | For | Against | Decision |
|---|---|---|---|
| **Build on n8n + OpenAI (our MVP)** | Fits Fellwerk's own rules (quiet days, vet rule, waitlist, rota); cheap to run; transparent; already working | Needs a freelancer; Fellwerk owns maintenance | **Chosen** for M2, M1 reminders and M3 |
| Booking-tool add-ons (reminders, online booking in Shore, Planity, etc.) | Ready, supported | Generic; no 24/7 language assistant, no staffing link | **Use alongside:** if the booking tool has good reminders and online booking, use them and connect our layer |
| Chatbot SaaS for salons | Fast to start | Doesn't see Fellwerk's calendar and rules; less control over data | Not chosen |

**Exit plan:** the workflow is generated from a script in the repo and every rule has a Python twin, so another freelancer or a different AI provider can take over (one HTTP node to change).

## 8. Main risks for the plan
| Risk | Plan |
|---|---|
| No usable booking-tool API | Nightly export of free slots to a sheet, as in the MVP |
| Staff don't trust or over-trust the drafts | Visible checks and flags, spot checks, champions, training |
| Works council concerns about M3 | Red lines in a works agreement; shadow plan first |
| Value lower than expected | Phase gates stop spending early; layer pays back from year 2 above ≈ €16k/year value |
| Peak season (May–June) | Train wave 1 in April; short rollout waves |

Full register: [`roi_risk_assessment.md`](roi_risk_assessment.md#5-risk-register).

## 9. Decisions we need from Chleo now
1. **Go for phase 0** (January 2027) with a budget of ≈ €55,000 for 2027.
2. **Name the ops lead** as owner of the AI layer (≈ 15 days in the build, 1 h/week afterwards).
3. **Pilot salons:** Prenzlauer Berg and Leipzig.
4. **Sign the AI policy** (section 4), including the staffing red lines.
5. **Approve talks with the works council** about M3 before August 2027.
