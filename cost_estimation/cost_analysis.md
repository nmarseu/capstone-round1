# Cost estimate: the Fellwerk AI operations layer

Rough numbers with visible assumptions. Every figure is tagged **source**, **estimate**, **synthetic** or **calculated**. Currency EUR; USD at ≈ 0.92 €/$ (estimate). Revenue base: €1.79 M/year, 28,134 grooms, average ticket €63.7 (synthetic).

## 1. Build (people's time)
Freelancer rate: **€95/h** median IT freelancer 2026 ([freelancermap](https://www.freelancermap.de/blog/stundensatz-it-freelancer/); 2025 average €105/h, [Computerwoche](https://www.computerwoche.de/article/3853444/freelancer-kompass-2025-it-freiberufler-verdienen-105-euro-in-der-stunde.html)) × 8 h = **€760/day**. Days are estimates.

| Module | What gets built | Freelancer days | Cost |
|---|---|---|---|
| Shared platform | n8n, WhatsApp Business API, calendar connection, LangSmith, DPA/DPIA support | 5 | €3,800 |
| **M2 Booking assistant** | Round 1 POC → production: live calendar, 4 channels, front-desk queue, 200-message test | 10 | €7,600 |
| **M1 Fill every slot** | Retrain risk model on real data, reminder + confirm flow, waitlist offers, win-back messages | 12 | €9,120 |
| **M3 Smart staffing** | Demand forecast per salon/weekday, shift suggestion sheet for managers | 8 | €6,080 |
| **Freelancer total** | | **35** | **€26,600** |
| Fellwerk ops lead (requirements, tests, review) | 15 days × ≈ €280 (estimate) | | €4,200 |
| Training (14 front desk + 10 managers × 3 h) | ≈ €25/h (estimate) | | €1,800 |
| **Build total** | | | **≈ €32,600** |

## 2. AI calls
| Item | Value | Label |
|---|---|---|
| Model | OpenAI **gpt-4o-mini**: $0.15 / 1M input, $0.60 / 1M output tokens | source: [OpenAI pricing](https://openai.com/api/pricing/) |
| M2 tokens per message | ≈ 3,350 in (rules + price list + ~100 free slots) + ≈ 113 out | **measured**, LangSmith (86,670 tokens for 25 messages) |
| M2 time per message | **2.1 s** average (2.0 s median, 3.0 s max) over 25 test messages | **measured**, LangSmith run 30 Nov 2026 ([results](../langsmith/README.md#results-run-on-30-nov-2026-gpt-4o-mini-25-messages)) |
| M2 cost per message | $0.0083 ÷ 25 ≈ $0.00033 ≈ **€0.0003** | **measured**, LangSmith |
| M2 per year | 34,500 written messages × 2 turns × €0.0003 ≈ **€21** | calculated |
| M1 messages (reminders, waitlist, win-back) | ≈ 75,000 short texts × ≈ €0.0002 ≈ **€15** | calculated |
| M3 | forecast is a statistical model, no LLM | €0 |
| **AI total** | **< €100 / year**, even ×10 with a bigger model < €1,000 | |

## 3. Tools and running costs (per year)
| Item | Cost / year | Label |
|---|---|---|
| n8n Cloud Pro (10k executions/month; Starter's 2.5k is too small) | €50 × 12 = **€600** | source: [n8n pricing](https://n8n.io/pricing) (annual billing). Alternative: self-host on an EU server ≈ €120/year (estimate) |
| WhatsApp Business API via a provider: provider fee ≈ €50/month + business-initiated template messages (reminders, waitlist, win-back) ≈ 75,000 × ≈ €0.04 | ≈ **€3,600** | estimate; check [Meta WhatsApp pricing](https://developers.facebook.com/docs/whatsapp/pricing) |
| LangSmith | free developer tier in the pilot; ≈ €450/year for one paid seat later | estimate; check [LangSmith pricing](https://www.langchain.com/pricing) |
| Small server for the risk model + forecast (or inside n8n) | ≈ €120 | estimate |
| Tableau Public, Google Sheets | €0 | free / already used |
| Freelancer maintenance (1 day/month) | €9,120 | estimate |
| Ops lead spot checks (1 h/week) | ≈ €1,800 | estimate |
| **Running total** | **≈ €15,800 / year** | |

## 4. Value per module (per year, at full run)
| Module | Calculation | Value | Label |
|---|---|---|---|
| **M1 Fill every slot** | Lost slots 12.7% → 9.0%: 3.7 points × 32,215 bookings × €63.7 | **≈ €76,000** | synthetic base; target supported by reminder data (9.7% vs 15.1%) and vendor −29–39% claim |
| | Win-back: 10% of 2,737 lapsed customers return for 2 visits × €63.7 | **≈ €35,000** | estimate |
| **M2 Booking assistant** | Staff time: 4,100 h × 50% saved × €23.4/h (Berlin groomer median €33,198 + 21% employer costs ÷ 1,720 h) | **≈ €48,000** | [gehalt.de](https://www.gehalt.de/beruf/hundefriseur) + estimate |
| | More bookings from 24/7 fast replies: +1% grooms (281 × €63.7) | **≈ €18,000** | conservative estimate (42% vs 25% booking rate fast vs slow) |
| | Add-on upsell: 3% of grooms add a €15–80 add-on (avg €30) | **≈ €25,000** | estimate |
| **M3 Smart staffing** | Serve +2% more grooms in the same paid hours (shift Tue/Wed hours to Fri/Sat): 563 × €63.7 | **≈ €36,000** | estimate |
| **Total** | | **≈ €238,000 / year** | ≈ 13% of revenue |

## 5. Result
| | Year 1 | Year 2+ |
|---|---|---|
| Cost | build €32,600 + running €15,800 = **≈ €48,400** | **≈ €15,800** |
| Value (phased: M2 live from month 4, M1 from month 6, M3 from month 9) | **≈ €110,000** | **≈ €238,000** |
| **Net** | **≈ +€62,000** | **≈ +€222,000** |
| Break-even | ≈ month 7 (3 months after M2 goes live) | |

**Sensitivity:** if every module delivers only **half** its value (≈ €119k/year), year 2 is still ≈ +€103k and break-even moves to ≈ month 9. If only M2's staff-time saving materialises (€48k), the layer still pays for itself from year 2. People's time, not AI calls, is the cost driver.
