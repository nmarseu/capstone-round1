# ROI and risk assessment: Fellwerk AI operations layer

**Scope.** The three modules of the AI operations layer (M1 Fill every slot, M2 24/7 booking assistant, M3 Smart staffing) for Fellwerk's 10 salons. All money in EUR. Every number comes from [`cost_estimation/cost_analysis.md`](cost_estimation/cost_analysis.md) (assumptions and sources there) or was **measured** on the MVP. Business data is **synthetic**; the real numbers come from the salon-owner calls and the pilot.

## 1. Summary for Chleo
| | Year 1 | Year 2 | 3 years |
|---|---|---|---|
| Cost | **€48,400** (build €32,600 + running €15,800) | €15,800 | **€80,000** |
| Value | **€110,000** (modules go live one after another) | €238,000 | **€586,000** |
| Net | **+€61,600** | +€222,200 | **+€506,000** |
| ROI (net ÷ cost) | **≈ 127%** | ≈ 1,400% | ≈ 630% |
| Payback | **≈ month 7** (3 months after M2 goes live) | | |

**Even if every module delivers only half** (€119k/year), the layer earns ≈ +€213k over 3 years and pays back in ≈ month 9. People's time is the cost driver; AI calls cost less than €100 a year.

## 2. Costs
| Item | Amount | Basis |
|---|---|---|
| Freelancer build: platform 5 d, M2 10 d, M1 12 d, M3 8 d | €26,600 | 35 days × €760 (€95/h median IT freelancer 2026) |
| Ops lead time (requirements, tests, review) | €4,200 | 15 days × ≈ €280 |
| Training (24 people × 3 h, incl. AI Act Art. 4) | €1,800 | ≈ €25/h |
| **Build total** | **€32,600** | one-off |
| n8n Cloud Pro | €600/yr | n8n pricing |
| WhatsApp Business API (provider + ≈ 75,000 template messages) | €3,600/yr | estimate |
| LangSmith, small server | ≈ €570/yr | estimate |
| AI calls (gpt-4o-mini) | **< €100/yr** | measured cost per message × volume |
| Freelancer maintenance (1 day/month) + ops-lead spot checks (1 h/week) | €10,900/yr | estimate |
| **Running total** | **≈ €15,800/yr** | |

### Measured on the MVP (Round 2, 1 Dec 2026)
| Metric | Value | Where |
|---|---|---|
| Input tokens per message | ≈ 1,550 (Round 1: 3,350; halved by sending only the named salon's slots) | [`langsmith/README.md`](langsmith/README.md#round-2-results) |
| Cost per message | ≈ $0.0003 (≈ €0.0003) | LangSmith, gpt-4o-mini prices |
| AI answer time | ≈ 2–3 s | LangSmith |
| Full n8n run per message (pilot set-up with Google Sheets via Apps Script) | ≈ 14 s | [`n8n/workflow_documentation.md`](n8n/workflow_documentation.md#tested-the-production-version-runs-round-2-1-dec-2026) |
| Weekly staffing + rota run, daily reminder run | a few seconds, no AI calls | n8n runs, 1 Dec 2026 |

At 34,500 written messages × 2 turns a year that is ≈ €21/year for M2. A model 10× more expensive would still cost < €1,000/year, so **model choice is a quality decision, not a cost decision.**

## 3. Value
| Module | Lever | Value / year | How sure |
|---|---|---|---|
| **M1** | Lost slots 12.7% → 9.0% (3.7 points × 32,215 bookings × €63.7) | €76,000 | Medium: reminder data in the history (9.7% no-show with reminder vs 15.1% without) and vendor claims (−29 to −39%) |
| **M1** | Win-back: 10% of 2,737 lapsed customers return for 2 visits (rebooking reminders built in the MVP) | €35,000 | Low–medium: estimate |
| **M2** | Staff time: 4,100 h × 50% saved × €23.4/h | €48,000 | Medium–high: the only lever that does not need customers to behave differently |
| **M2** | +1% grooms from fast 24/7 replies | €18,000 | Medium: fast replies book 42% vs 25% |
| **M2** | Add-on upsell: 3% of grooms add ≈ €30 | €25,000 | Low: estimate |
| **M3** | +2% grooms in the same paid hours (move Tue/Wed hours to Fri/Sat) | €36,000 | Medium: MVP plan moves −24 h Wed, −13 h Tue, +32 h Sat per week |
| **Total** | | **≈ €238,000** | ≈ 13% of revenue (€1.79 M) |

**Year 1 is phased:** M2 live from month 4, M1 from month 6, M3 from month 9 ([`cost_estimation/timeline_estimate.md`](cost_estimation/timeline_estimate.md)) → ≈ €110k.

**Not counted (upside):** less stress at the front desk, fewer customers lost to a competitor on a full Saturday, data for future decisions (which salon needs a new groomer).

## 4. Sensitivity
| Case | Value / year | Year 1 net | Year 2 net | Payback |
|---|---|---|---|---|
| Base | €238k | +€62k | +€222k | month 7 |
| Every module at **half** value | €119k | ≈ +€7k | +€103k | month 9 |
| **Only M2 staff time** works (€48k) | €48k | ≈ −€12k | +€32k | month ≈ 17 |
| Build cost +50% (overrun to ≈ €49k) | €238k | +€45k | +€222k | month 8 |
| Freelancer rate +30% and WhatsApp messages 2× price | €238k | ≈ +€48k | ≈ +€217k | month 7–8 |

**Break-even value:** the layer pays for itself from year 2 as long as it creates more than **≈ €16k/year**, which is about one third of M2's staff-time saving alone.

## 5. Risk register
Scale 1 (low) to 5 (high). Score = likelihood × impact. Owner = who watches it.

| # | Risk | L | I | Score | Mitigation (in the MVP or planned) | Owner |
|---|---|---|---|---|---|---|
| R1 | **AI invents a price, slot or service** and a customer relies on it | 2 | 5 | 10 | Real price list and live slots in the prompt; rule checks on every € amount and slot after the AI answers (MVP: 0 invented prices/slots in 30 test messages); front desk sends every draft in the pilot | Ops lead |
| R2 | **Staff over-trust the drafts** and click send without reading | 3 | 4 | 12 | Flags with reasons (`check_notes`) in every row; weekly spot check of 20 conversations; Art. 4 training | Salon managers |
| R3 | **Value is lower than planned** (synthetic data; no-show model AUC 0.62 on synthetic data) | 3 | 3 | 9 | Pilot in 2 salons with go/no-go criteria before rollout; retrain on real bookings; sensitivity shows payback from year 2 even at half value | Chleo |
| R4 | **Booking tool has no API** for live free slots | 3 | 3 | 9 | MVP already works from a sheet of free slots (nightly export); asked in the salon-owner calls (questions 1–2) | Freelancer |
| R5 | **WhatsApp Business API approval is slow** or template messages cost more | 3 | 2 | 6 | Start with web form (landing page built), email and Instagram; message prices checked before M1 rollout | Ops lead |
| R6 | **Groomers feel watched** by the rota; works council blocks M3 | 3 | 4 | 12 | Rota uses only contract days, declared skills and a fixed day off, no performance data (red lines in [`eu_ai_act_compliance.md`](eu_ai_act_compliance.md#31-the-rota-why-we-keep-it-out-of-the-high-risk-class-and-what-would-bring-it-in)); suggestion only, managers decide; works council informed before M3 (BetrVG §87) | Chleo + ops lead |
| R7 | **GDPR breach or complaint** (messages, dog owners, employees) | 2 | 4 | 8 | Only message text to OpenAI, DPA, 90-day retention, consent for reminders, DPIA screening ([`gdpr_documentation.md`](gdpr_documentation.md)) | External DPO |
| R8 | **Missing AI disclosure** (Art. 50 applies from 2 Aug 2026, before the pilot) | 2 | 3 | 6 | Disclosure line on the landing page (done); WhatsApp greeting and email footer before go-live (pre-pilot checklist) | Ops lead |
| R9 | **Pilot set-up is not secure enough for production:** the Apps Script bridge is a web app open to "Anyone" with the URL | 3 | 4 | 12 | URL kept out of the public repo; script can only read input tabs and append to output tabs; formula injection blocked. **Production: replace with n8n's Google sign-in or a service account on an EU-hosted n8n, and sign webhook calls** | Freelancer |
| R10 | **OpenAI down, key expired, calendar unreachable** | 3 | 2 | 6 | Error paths in the MVP: the message is still saved as "MANUAL – no AI draft", a row goes to `error_log`, the manager is alerted; nothing is lost | Freelancer |
| R11 | **Reminders feel like spam** or are sent without consent | 2 | 3 | 6 | Only dogs with `reminder_consent = true` and no next booking; one reminder 4 weeks after a visit; template text, no AI; one-tap opt-out | Ops lead |
| R12 | **Model or provider changes** (price, behaviour, deprecation) | 2 | 2 | 4 | Model name logged in every `drafts` row; LangSmith test set re-run before any model change; provider can be swapped (one HTTP node) | Freelancer |
| R13 | **Key-person risk:** one freelancer knows the flow | 3 | 3 | 9 | Workflow generated from a script in the repo, documentation per node, Python twins of every rule; maintenance contract | Chleo |
| R14 | **Costs creep** with volume | 1 | 2 | 2 | ≈ €0.0003 per message; budget alerts in OpenAI and LangSmith | Ops lead |

**Top risks (score ≥ 12):** over-trust (R2), groomers and works council (R6), pilot security set-up (R9). All three have a concrete action before the pilot.

### Heat map
| Impact ↓ / Likelihood → | 1 | 2 | 3 |
|---|---|---|---|
| **5** | | R1 | |
| **4** | | R7 | R2, R6, R9 |
| **3** | | R8, R11 | R3, R4, R13 |
| **2** | R14 | R12 | R5, R10 |

## 6. What we measure in the pilot (go / no-go)
| KPI | Target | Data source |
|---|---|---|
| Correct category | ≥ 85% on 200 real messages (MVP: 93% on 30 synthetic) | LangSmith |
| Invented prices or slots | **0** | rule checks in every `drafts` row |
| Drafts sent with small or no edits | ≥ 80% | front-desk queue |
| Median first reply | < 5 min, 24/7 (today 1.7 h) | `drafts` timestamps |
| Lost slots in the pilot salons | < 9% (today 12.7%) | booking tool |
| Staff using it daily | ≥ 70% | n8n executions |
| Complaints about messages | < 1% | `error_log`, manager alerts |

If the pilot misses these, we stop or fix before rolling out. That keeps the downside small: the most Fellwerk can lose is roughly the year-1 cost of €48k, and the pilot gate stops most of it from being spent.
