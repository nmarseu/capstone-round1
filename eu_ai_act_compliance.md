# EU AI Act compliance: Fellwerk AI operations layer

**Scope.** Fellwerk (10 dog-grooming salons, ~55 people, HQ Berlin) builds and uses one AI operations layer with three modules: **M1 Fill every slot** (no-show risk score, reminders, waitlist, rebooking reminders), **M2 24/7 booking assistant** (the n8n MVP), **M3 Smart staffing** (weekly staffing plan and rota by name). This file classifies each part under the EU AI Act (Regulation (EU) 2024/1689), lists the duties that follow, and shows where the MVP already meets them.

**Status: "prepared", not "certified".** This is a student assessment, not legal advice. Before the pilot, the external data protection officer and a lawyer should confirm it.

## 1. Our role under the Act
| Question | Answer | Why |
|---|---|---|
| Are we a **provider**? | **Yes**, for the layer as a whole | Fellwerk builds the system (with a freelancer) and puts it into service under its own name for its own use (Art. 3(3), 3(11)). |
| Are we a **deployer**? | **Yes** | Fellwerk uses the system in its salons (Art. 3(4)). |
| Is the AI model a general-purpose AI model? | Yes, but **not ours** | We call OpenAI `gpt-4o-mini` through the API. The GPAI duties (Arts. 51–56) sit with OpenAI as the model provider; we are a downstream user and rely on its documentation and usage policies. |
| SME? | **Yes** | ~55 people. The Act's SME measures (sandboxes priority access, proportionate fines, simplified documentation where offered) apply. |

## 2. Prohibited practices check (Art. 5), in force since 2 Feb 2025
| Prohibited practice | Do we do it? |
|---|---|
| Manipulative or deceptive techniques, exploiting vulnerabilities | **No.** The assistant proposes slots and one optional add-on, never pressure ("one short, optional sentence, never push it", prompt rule 6). |
| Social scoring | **No.** The no-show score only decides who gets an *extra reminder*; it is never used to refuse, charge deposits or raise prices. |
| **Emotion recognition in the workplace** | **No.** M3 uses booked hours, contract days and declared skills. No voice, face, text sentiment or behaviour of employees. |
| Biometric categorisation, remote biometric identification, facial scraping | **No.** No biometric data at all. |
| Predicting crimes from profiling | **No.** |

**Result: nothing prohibited.**

## 3. Risk class per component
| Component | What it does | Risk class | Reasoning |
|---|---|---|---|
| **M2 booking assistant** (MVP) | Reads customer messages, proposes real free slots, drafts a reply; front desk confirms | **Limited risk: transparency (Art. 50(1))** | An AI system that interacts directly with people. Not in Annex III (not access to essential public/private services, not credit, not insurance pricing). |
| **M2 landing page** | Booking form; the request goes through the same assistant | Limited risk (same system) | The customer must know that the reply is prepared with AI. |
| **M1 no-show risk score** | Logistic regression ranks bookings by no-show risk; high risk → extra reminder | **Minimal risk** | Profiling of customers, but not for any Annex III purpose: no access to an essential service, no credit score, no price. Used only to *add help*. GDPR still applies (see [`gdpr_documentation.md`](gdpr_documentation.md)). |
| **M1 rebooking reminders, waitlist offers** | Rule-based templates (no AI text), 4 weeks after a visit / when a slot frees | **Minimal risk** (largely not AI) | Deterministic rules on dates and slots. Marketing law (UWG §7) and GDPR consent are the real constraints. |
| **M3 staffing plan** (hours per salon and weekday) | Moves the same paid hours to the days customers book | **Minimal risk** | Planning at salon level from booking volumes. No person is assessed. |
| **M3 rota by name** | Assigns named groomers to days from contract days, declared skills and a fixed day off | **Borderline Annex III point 4(b): analysed below** | Annex III 4(b) covers AI "to allocate tasks based on individual behaviour or personal traits or characteristics or to monitor and evaluate performance and behaviour" in work relationships. |

### 3.1 The rota: why we keep it out of the high-risk class, and what would bring it in
**Facts about our rota (see `n8n/code/rota.js`, `scripts/staffing_plan.py`):**
- Inputs per employee: salon, days per week (contract), contract hours, **declared** skills (e.g. "large dogs", "hand stripping"), one day they never work. **No performance data, no speed, no customer ratings, no absences history, no behaviour.**
- The rule is fixed and explainable: head count per day in proportion to demand; shifts go to whoever has the most contract days left; a large-dog groomer on every day if possible. Same input, same output.
- The output is a **suggestion** in the `rota` tab and the Monday email. The salon manager builds the real rota.

**Assessment.**
1. **Is it "AI" at all?** The rota and the staffing plan are deterministic rules written by people, not machine-learned and not inferring from data in the sense of Art. 3(1) and the Commission's AI-system guidelines. Strong argument that **M3 as built is not an AI system**. We do not rely on this alone, because a future version with a learned demand forecast would be AI.
2. **If it is AI, is it Annex III 4(b)?** It allocates work, but **not based on individual behaviour or personal traits**: contract days and declared qualifications are terms of the contract, not traits or behaviour. It does **not monitor or evaluate** anyone.
3. **Even if 4(b) applied, Art. 6(3) derogation:** the system performs a **narrow procedural task** and a **preparatory task** to a human decision (Art. 6(3)(a) and (d)), and it does **no profiling of natural persons** (which would make it high-risk regardless).
4. **Duty if we rely on Art. 6(3):** document the assessment (this section) **before** putting it into service (Art. 6(4)) and register it in the EU database (Art. 49(2)) once those obligations apply. Keep the document with the rota code.

**Red lines that would make it high-risk (we do not cross them):**
| If we added... | ...it becomes |
|---|---|
| Groomer speed, dogs per hour, customer ratings, complaint counts as inputs | Evaluation of performance → **high-risk** (Annex III 4(b)) |
| Sick days or lateness history to decide who gets which shift | Allocation based on behaviour → **high-risk** |
| Automatic publishing of the rota without a manager | Loses the "preparatory" argument; also a works-council and GDPR Art. 22 problem |

These red lines are written into the strategic plan ([`strategic_plan.md`](strategic_plan.md), governance) so nobody adds them "just as an extra column".

## 4. Duties that apply to us, and how the MVP meets them
| Duty | Article | Applies from | What we do | Status in the MVP |
|---|---|---|---|---|
| **AI literacy** of staff who use the system | Art. 4 | 2 Feb 2025 | 3-hour training per salon: what the assistant can and cannot do, why it drafts and never sends, how to spot an invented slot or price, when to escalate. Short one-page guide at the front desk. | Planned in the rollout (`cost_estimation/timeline_estimate.md`, phase 4). The MVP shows *why* a draft is flagged (`check_notes`), which is the core of the training. |
| **Tell people they interact with an AI** | Art. 50(1) | 2 Aug 2026 | Every automated first reply starts with a line such as "Hallo! Ich bin der digitale Assistent von Fellwerk, ein Mensch aus dem Team prüft jede Buchung." The landing page says: "Your request is read by Fellwerk's AI assistant, which prepares a reply. A person from our team checks every reply and every booking before anything is sent." | **Landing page: done** (1 Dec 2026). In the pilot every draft is sent by a person; the line is still added to the WhatsApp greeting and email footer before go-live. **To do before pilot.** |
| Human oversight and use according to instructions | (good practice; Art. 26 for high-risk) | — | Front desk confirms every booking; manager alert for complaints, health, invented prices or slots, missing info, AI errors; managers build the rota. | **Done:** no "send", "book" or "publish rota" node exists. |
| Logging and traceability | (good practice; Art. 12 for high-risk) | — | Every message → `drafts` row (input, output, category, checks, tokens, model). Every failure → `error_log`. Every test run traced in LangSmith. | **Done** in the MVP. |
| Accuracy and robustness testing | (good practice; Art. 15 for high-risk) | — | 30-message test set with 11 rule-based checks; pilot exit criteria ≥ 85% correct category and **0 invented prices or slots** on 200 real messages. | **Done** for the test set (`langsmith/README.md`); 200 real messages in phase 1. |
| Art. 6(3) assessment for the rota | Art. 6(4), 49(2) | with Annex III duties | Section 3.1 of this file. | **Done** (document); registration when it applies. |

## 5. Timeline: what applies when
| Date | What applies | Relevance for Fellwerk |
|---|---|---|
| 1 Aug 2024 | Act enters into force | — |
| **2 Feb 2025** | Prohibitions (Art. 5) and **AI literacy (Art. 4)** | Training before staff use the assistant. |
| 2 Aug 2025 | GPAI model obligations, governance, penalties | OpenAI's duties, not ours. |
| **2 Aug 2026** | **Transparency obligations (Art. 50)** | Already applies to the pilot (planned Mar 2027): AI disclosure is mandatory. |
| 2 Dec 2027 (was 2 Aug 2026) | Annex III high-risk obligations, as **reported** after the Digital Omnibus on AI | Only relevant if the rota ever became high-risk (section 3.1). |
| 2 Aug 2028 (was 2 Aug 2027) | Annex I high-risk (products), as reported | Not relevant. |

**Note on the Digital Omnibus.** A provisional political agreement (May 2026) postponed the high-risk dates; later reports say the amending regulation was adopted and published in July 2026, and that Art. 50 was **not** postponed. The same agreement proposed to soften Art. 4 into a duty to *support* AI literacy. We could not verify the final text against the Official Journal, so we plan as if Art. 4 and Art. 50 apply in full. Sources: [Gibson Dunn, May 2026](https://www.gibsondunn.com/eu-ai-act-omnibus-agreement-postponed-high-risk-deadlines-and-other-key-changes/), [European Commission, 2 Aug 2026](https://commission.europa.eu/news-and-media/news/safer-and-more-transparent-ai-2026-08-02_en), [Obligara, Nov 2026](https://obligara.com/news/2026-11-13-eu-ai-act-digital-omnibus-delay). **Check EUR-Lex before the pilot.**

## 6. Penalties, and why this matters for a 10-salon company
Fines scale with turnover and are proportionate for SMEs, but the bigger risk for Fellwerk is trust: a customer who finds out they were "talking to a bot" without being told, or groomers who feel watched by an algorithm, would hurt the brand more than a fine. That is why transparency and the red lines in section 3.1 are design rules, not paperwork.

## 7. Compliance checklist before the pilot (owner: ops lead)
- [x] AI disclosure line on the landing page (Art. 50), done 1 Dec 2026.
- [ ] Same line in the WhatsApp greeting and email footer (Art. 50).
- [ ] AI literacy training done for every front-desk person and manager in the 2 pilot salons; attendance list kept (Art. 4).
- [ ] This assessment reviewed by the external DPO / lawyer; section 3.1 signed off by the ops lead.
- [ ] Works council informed about M3 before it is used (see GDPR file).
- [ ] OpenAI usage policy and model documentation filed; model version pinned and logged (`model` column in `drafts`).
- [ ] Red lines for M3 written into the AI policy.
- [ ] Re-check this file when M3 gets a learned forecast or when any new input about employees is added.
