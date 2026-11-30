# Cost estimate: UC1 enquiry triage + reply drafts

Rough numbers, visible assumptions. Every figure is tagged **source**, **estimate** or **synthetic**. Currency EUR; USD converted at ≈ 0.92 €/$ (estimate).

## 1. Volume the tool has to handle
| Item | Value | Label |
|---|---|---|
| Messages + calls per year (10 salons) | 49,247 | synthetic (`inbound_messages.csv`) |
| Of which **written** (WhatsApp, Instagram, email, web form), i.e. what the AI can read | ≈ 70% → **≈ 34,500 / year ≈ 2,900 / month** | synthetic |
| Staff time per message today | 2.5–7.5 min, avg ≈ 5 min | estimate (own timing) |
| Staff hours on messages today | ≈ 4,100 h / year | synthetic |

## 2. Costs
### a) Build (people's time)
| Item | Days | Rate | Cost | Label |
|---|---|---|---|---|
| Freelancer (n8n + OpenAI + WhatsApp/email hookup, prompt, tests) | 12 | €95/h × 8 h = €760/day | €9,120 | rate: median IT freelancer rate 2026 [freelancermap](https://www.freelancermap.de/blog/stundensatz-it-freelancer/) (2025 avg €105/h, [Computerwoche](https://www.computerwoche.de/article/3853444/freelancer-kompass-2025-it-freiberufler-verdienen-105-euro-in-der-stunde.html)); days: estimate |
| Fellwerk ops lead (requirements, test messages, review) | 6 | ≈ €280/day | €1,680 | estimate (salary-based) |
| Staff training (14 front desk + 10 salon managers × 2 h) | 48 h | ≈ €25/h | €1,200 | estimate |
| **Build total** | | | **≈ €12,000** | |

### b) AI calls
| Item | Value | Label |
|---|---|---|
| Model | OpenAI **gpt-4o-mini** | choice |
| Price | $0.15 per 1M input tokens, $0.60 per 1M output tokens | source: [OpenAI pricing](https://openai.com/api/pricing/) |
| Tokens per message | ≈ 800 in (prompt incl. price list) + ≈ 200 out | estimate; replaced by the **measured** LangSmith value after the test run |
| **Cost per message** | ≈ $0.00024 ≈ **€0.0002** | calculated |
| **Per year** (34,500 messages) | ≈ **€8** (even ×10 with a bigger model: < €100) | calculated |

### c) Tools and hosting (per year)
| Tool | Plan | Cost / year | Label |
|---|---|---|---|
| n8n Cloud | Pro, 10k executions/month (Starter's 2.5k is too small for ≈ 2,900/month) | €50 × 12 = **€600** | source: [n8n pricing](https://n8n.io/pricing) (annual billing). Alternative: self-host Community Edition on a small EU server ≈ €10/month (estimate) |
| LangSmith | Free developer tier for the pilot; paid seat only if more people need access | €0 (pilot) | estimate, check [LangSmith pricing](https://www.langchain.com/pricing) |
| WhatsApp Business API via a provider (BSP) | customer-started service chats; provider fee | ≈ €600 | estimate; check [Meta WhatsApp pricing](https://developers.facebook.com/docs/whatsapp/pricing) |
| Google Sheets / Gmail | already in use | €0 | — |
| Tableau Public | dashboard | €0 | free |
| **Tools total** | | **≈ €1,200 / year** | |

### d) Running the tool
| Item | Cost / year | Label |
|---|---|---|
| Freelancer support, prompt updates (½ day / month) | 6 days × €760 = **€4,560** | estimate |
| Weekly spot check of 20 drafts by ops lead (30 min/week) | ≈ €900 | estimate |

**Year-1 total ≈ €12,000 + €8 + €1,200 + €5,460 ≈ €18,700. Following years ≈ €6,700.**

## 3. Value
| Lever | Calculation | Value / year | Label |
|---|---|---|---|
| **Staff time saved** | 4,100 h × **50%** saved (reading + approving a draft instead of typing) = 2,050 h × **€23.4/h** | **≈ €48,000** | hourly cost = Berlin groomer median €33,198 ([gehalt.de](https://www.gehalt.de/beruf/hundefriseur)) + 21% employer costs ÷ 1,720 h (estimate) |
| **More bookings from faster replies** | +1% more completed grooms (28,167 × 1% × €64 avg ticket) | **≈ €18,000** | conservative estimate; synthetic data shows 42% vs 25% booking rate for fast vs slow replies |
| **Total value** | | **≈ €66,000** | |

The freed hours are worth more if groomers use them to groom (one extra dog ≈ €64 revenue per ~1.5 h), but we count only salary cost to stay conservative.

## 4. Result
| | Year 1 | Year 2+ |
|---|---|---|
| Cost | ≈ €18,700 | ≈ €6,700 |
| Value | ≈ €66,000 (≈ €44,000 if go-live after a 4-month build + pilot) | ≈ €66,000 |
| **Net** | **≈ +€25,000 to +€47,000** | **≈ +€59,000** |
| Break-even | ≈ month 3–4 after go-live | |

**Sensitivity:** if only 25% of handling time is saved and bookings don't grow, value ≈ €24,000/year: still above year-2 cost, break-even moves to ≈ month 9. The AI calls themselves are never the cost driver; people's time is.

Not included: UC2 (reminders). If it lowers lost slots from 12.3% to 9%, that is ≈ 1,060 slots × €64 ≈ **€68,000/year** more revenue (synthetic data, estimate), for similar tool costs.
