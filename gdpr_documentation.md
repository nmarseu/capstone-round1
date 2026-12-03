# GDPR documentation: Fellwerk AI operations layer

**Scope.** Personal data processed by the three modules (M1 Fill every slot, M2 24/7 booking assistant, M3 Smart staffing) as built in the MVP and as planned for the pilot. Fellwerk is the **controller** (Art. 4(7) GDPR). The AI Act side is in [`eu_ai_act_compliance.md`](eu_ai_act_compliance.md).

**Status: "prepared", not "compliant".** This is a student assessment, not legal advice. The external data protection officer (DPO) reviews it before the pilot. **All data in the MVP is synthetic** (invented customers, dogs and employees); no real personal data was used to build or test it.

## 1. Data inventory (record of processing, Art. 30)
| # | Data | People | Fields | Where it is stored | Module |
|---|---|---|---|---|---|
| D1 | **Customer messages** | Dog owners | Message text, channel, received time, salon; contact (phone/email) and first name from the landing page | n8n execution, `drafts` tab | M2 |
| D2 | **AI drafts and checks** | Dog owners | Category, breed, dog size, dog name, proposed slots, draft reply, flags, tokens, model | `drafts` tab | M2 |
| D3 | **Booking history** | Dog owners | Customer id, salon, date, service, status (completed / no-show / cancelled), channel, reminder sent | booking tool → sheet export; the demo week's schedule (dog, breed, service, owner first name, contact, assigned groomer) in the `bookings` tab | M1, M3 |
| D4 | **Dog database** | Dog owners | Dog name, owner first name, language, breed, size, coat, salon, first/last visit, visits, last service, usual interval, favourite weekday, preferred channel, **reminder consent**, next booking | `dogs` tab | M1 |
| D5 | **Waitlist and offers** | Dog owners | Name, dog, salon, preferred days, language, date added; drafted offer | `waitlist`, `waitlist_offers` tabs | M1 |
| D6 | **Rebooking reminders** | Dog owners | Dog, owner, offered slots, reminder text, channel, status | `reminders` tab | M1 |
| D7 | **No-show risk score** | Dog owners | Score per booking from new/known customer, lead time, channel, past no-shows, reminder | model output | M1 |
| D8 | **Employee data** | Groomers | Name, salon, role, days per week, contract hours, declared skills, one day they never work | `employees` tab | M3 |
| D9 | **Rota suggestion** | Groomers | Who works which day, hours, open shifts | `rota` tab, Monday email to managers | M3 |
| D10 | **Error log** | Dog owners | Message id, channel, what was missing, next step (message text only if needed to handle it) | `error_log` tab | all |
| D11 | **Test traces** | none (synthetic) | 30 synthetic messages and outputs | LangSmith (EU) | M2 testing |

**No special categories (Art. 9).** No health data about people, no biometrics. A dog's skin problem is not personal health data. If a customer writes about their *own* health or disability (e.g. "I can't walk far, can you pick up the dog?"), the message is flagged for a person and not used for anything else.

## 2. Legal basis per purpose (Art. 6)
| Purpose | Data | Legal basis | Notes |
|---|---|---|---|
| Answer a booking request and propose slots | D1, D2 | **Art. 6(1)(b)** steps before / performance of a contract | The customer asked for it. |
| Use an AI provider to draft the reply | D1 (message text only) | Art. 6(1)(b) + processor contract (Art. 28) | See section 4. |
| Booking reminder before an appointment; extra reminder for high-risk bookings | D3, D7 | **Art. 6(1)(b)** (service reminder about a booked appointment) / **Art. 6(1)(f)** legitimate interest (fewer empty slots) | The score only adds a reminder. It never refuses, charges a deposit or changes a price, so it has no legal or similarly significant effect (Art. 22 not triggered). Balancing test documented in the DPIA. |
| **Rebooking reminder 4 weeks after a visit** (marketing) | D4, D6 | **Consent, Art. 6(1)(a) + §7 UWG** for WhatsApp, SMS and email | On the landing page the customer ticks an un-ticked box (`reminder_consent`). Only dogs with `reminder_consent = true` and no next booking get one (rule in `n8n/code/rebooking_reminders.js`). Email to existing customers could also use §7(3) UWG, but we use consent for all channels to keep one rule. Every reminder offers a one-tap opt-out. |
| Waitlist offer when a slot frees | D5 | Art. 6(1)(b) | The customer asked to be on the waitlist. |
| Staffing plan per salon | D3 (aggregated) | Art. 6(1)(f) | Counts per salon and weekday; no person in it. |
| **Rota suggestion by name** | D8, D9 | **Art. 6(1)(b)** employment contract + **Art. 88 GDPR / §26 BDSG** | Since CJEU C-34/21 (30 Mar 2023) §26(1) BDSG is doubtful as a stand-alone basis, so we rely on Art. 6(1)(b) (scheduling is part of running the contract) and, once one exists, a **works agreement** (Art. 88(1), §87 BetrVG). Only contract terms and declared skills are used: no performance, absence or behaviour data. |
| Error log, logging, tests | D10, D11 | Art. 6(1)(f) (security, quality) | Data minimised; synthetic for tests. |

## 3. Data minimisation in the MVP (Art. 5(1)(c), Art. 25)
- **Only the message text goes to OpenAI.** Name, phone and email from the landing page stay in n8n and the sheet; the AI sees "Booking request from the website. Salon … Dog: Bella, Shih Tzu …" plus the price list and that salon's free slots (checked in `scripts/build_n8n_workflow.py`, Prepare message node).
- **One salon's slots per call** (Round 2), not all 100: less data and half the tokens.
- **Reminders are template text, no AI**: owner data in D4 never goes to an AI provider.
- **The rota uses no AI and no performance data** (red lines in [`eu_ai_act_compliance.md`](eu_ai_act_compliance.md#31-the-rota-why-we-keep-it-out-of-the-high-risk-class-and-what-would-bring-it-in)).
- **No phone numbers or names in LangSmith**; test data is synthetic.
- **Customer text is never written as a spreadsheet formula** (Apps Script guard against formula injection).

## 4. Processors and transfers (Art. 28, Chapter V)
| Processor | What it does | Contract | Transfer | To do |
|---|---|---|---|---|
| **OpenAI** (API, `gpt-4o-mini`) | Reads message text, returns the draft | OpenAI Data Processing Addendum; API data not used for training by default | US → EU-US Data Privacy Framework if OpenAI is certified, otherwise SCCs; use **EU data residency** if available for the account | Sign DPA, check DPF status, set zero/short retention if offered, file usage policy |
| **Google Workspace** (Sheets, Gmail, Apps Script) | Stores slots, drafts, reminders, rota; sends manager alerts | Google Cloud/Workspace DPA | SCCs + DPF; data region EU where the plan allows | Business account, not a personal Gmail; DPA accepted in the admin console |
| **n8n** | Runs the workflow | n8n Cloud DPA (EU-hosted, Frankfurt) or self-host on an EU server | none if EU | The MVP ran on the bootcamp server with synthetic data only; production moves to EU-hosted n8n |
| **LangSmith** | Test traces | LangChain DPA, **EU region** (used in Round 2) | none if EU | Keep only synthetic or anonymised test sets |
| **WhatsApp Business API provider** (planned) | Channel for messages and reminders | Provider DPA + Meta terms | check | Choose an EU provider |
| **GitHub Pages** (landing page) | Serves the static page; the form posts to n8n, not to GitHub | — | — | No personal data stored on GitHub |

## 5. Retention (Art. 5(1)(e))
| Data | How long | Why |
|---|---|---|
| Messages and drafts (D1, D2), error log (D10) | **90 days**, then delete | Enough to handle the request and spot-check quality |
| Booking history (D3) | As long as needed for the customer relationship; invoices 8–10 years (§147 AO, §257 HGB) | Tax law for invoices only |
| Dog database (D4) | Delete or anonymise **3 years after the last visit**, or at once on request | Inactive customers |
| Reminder consent | As long as the consent is used + proof of consent for 3 years | Burden of proof (Art. 7(1)) |
| Waitlist (D5), reminders (D6) | Until the slot passes / 90 days | Purpose ends |
| No-show score (D7) | Recomputed per booking, not stored beyond the booking | Purpose ends |
| Rota suggestion (D9) | **2 years** | Working-time records (§16(2) ArbZG) |
| Employee data (D8) | End of employment + statutory periods | Employment law |
| LangSmith traces | Synthetic only; delete after the project | Testing |

The pilot needs a weekly n8n clean-up job for the 90-day rule (not in the MVP yet).

## 6. Rights of the people (Art. 12–22)
| Right | How |
|---|---|
| Information (Art. 13) | The landing page already says that an AI assistant prepares the reply and a person checks it. Still to add: a privacy notice on the landing page, link in the WhatsApp greeting and email footer: what we collect, AI provider, retention, rights, DPO contact |
| Access, rectification, erasure (Art. 15–17) | Front desk finds the customer by contact in the sheet / booking tool; deletion removes rows in `drafts`, `bookings`, `dogs`, `waitlist`, `reminders` |
| Objection (Art. 21) / withdraw consent (Art. 7(3)) | "STOP" or one tap in any reminder sets `reminder_consent = false` |
| **Automated decisions (Art. 22)** | **Not triggered:** a person sends every reply and confirms every booking; the score only adds a reminder; managers build the real rota from the suggestion |

## 7. DPIA screening (Art. 35)
| Criterion (EDPB / DSK list) | Here? |
|---|---|
| New technology (LLM) | Yes |
| Evaluation or scoring | Yes, mild (no-show score, M1) |
| Systematic monitoring of employees | **No** (rota from contract data only) |
| Large scale | No (10 salons, ≈ 7,500 customers) |
| Vulnerable people, special categories | No |
| Automated decisions with legal effect | No |

Two criteria are met, so we **do a short DPIA before the pilot** (planned in phase 0 of the [timeline](cost_estimation/timeline_estimate.md)). Main risks and measures are already in [`roi_risk_assessment.md`](roi_risk_assessment.md#5-risk-register) (R1, R6, R7, R9).

## 8. Security (Art. 32)
| Measure | Status |
|---|---|
| API keys in n8n credentials / a local `.env`, never in the repo | **Done** (`.env` is git-ignored) |
| Apps Script web-app URL kept out of the public repo | **Done** |
| Apps Script can only read input tabs and append to output tabs; no delete, no formulas from customer text | **Done** |
| Webhook and Apps Script reachable by anyone with the URL | **Gap (MVP only).** Production: n8n with Google sign-in or a service account, webhook with a header secret, EU hosting |
| Access to the sheet: ops lead and salon managers only | To set up for the pilot |
| Every AI call logged with model and tokens; failures to `error_log` | **Done** |

## 9. Employees and the works council
- **BetrVG §87(1) no. 6:** any technical system *able* to monitor performance or behaviour needs the works council's agreement. The rota does not monitor anyone, but because it handles employee data by name, we **inform the works council before M3 goes live** and offer a short works agreement that writes the red lines down (no performance, absence or behaviour data; suggestion only).
- **BetrVG §87(1) no. 2:** start and end of working time and its spread over the week is co-determined. The rota stays a suggestion; the agreed rota process does not change.
- Groomers can see their own data in the `employees` tab and correct their declared skills and fixed day off.

## 10. Before the pilot: GDPR checklist (owner: ops lead with the DPO)
- [ ] DPAs signed: OpenAI, Google, n8n, WhatsApp provider; transfer basis checked.
- [ ] Short DPIA done and filed.
- [ ] Privacy notice (Art. 13) on the landing page and linked from WhatsApp and email.
- [x] **Landing page: the reminder checkbox starts un-ticked** (fixed 1 Dec 2026; pre-ticked boxes are not valid consent, CJEU C-673/17 *Planet49*), and the page says that an AI assistant prepares the reply and a person checks it (AI Act Art. 50).
- [ ] Opt-out ("STOP") sets `reminder_consent = false`; proof of consent stored with a timestamp.
- [ ] 90-day clean-up job for `drafts`, `error_log`, `waitlist_offers`, `reminders`.
- [ ] Replace the open Apps Script bridge with authenticated access; webhook secret.
- [ ] Works council informed about M3; employees told what the rota uses.
- [ ] Record of processing (section 1) kept up to date when a module changes.
