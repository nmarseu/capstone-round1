# Sector research: dog grooming in Germany

## 1. Sector and company

| | |
|---|---|
| **Sector** | Pet services: dog grooming salons (Hundesalons), Germany |
| **Company** | **Fellwerk** (invented name), a chain of **10 dog grooming salons**, head office in **Berlin** |
| **Locations** | 5 in Berlin (Prenzlauer Berg, Friedrichshain, Kreuzberg, Charlottenburg, Steglitz), plus Potsdam, Hamburg, Leipzig, Munich and Cologne |
| **Size** | **~55 people → Medium (50–250)**: ~34 groomers (many part-time, ≈ 27 FTE), ~14 front-desk staff and assistants, 7 at head office (CEO Chleo, operations, marketing, bookkeeping, one person who "does the IT") |
| **Revenue** | ≈ €1.8 M per year, ≈ 28,000 grooms, average ticket ≈ €64 (synthetic, see `data/`) |
| **Tools today** | A simple booking calendar, WhatsApp Business on one phone per salon, Instagram, a shared email inbox, Excel |

Why this sector: the founder (Nicolo) is evaluating opening a grooming chain in Berlin for real, so this research doubles as a first business check.

Why "medium": 10 salons are more than one owner can run by phone, but there is no IT department. Chleo needs **small tools that plug into WhatsApp, email and the calendar**, not a new ERP.

## 2. The market (real numbers)

| Fact | Number | Source |
|---|---|---|
| Dogs in German households (2025) | **10.0 million**, in every fifth household | [ZZF/IVH 2025](https://www.zzf.de/fileadmin/ZZF/Pressemeldungen/2026/2026_04_27_Marktdaten_der_Heimtierbranche/IVH_ZZF_PM_Der_Deutsche_Heimtiermarkt_2025.pdf) |
| Pets in German households (2025) | 33.4 million; 43% of households have a pet | ZZF/IVH 2025 (same) |
| German pet product market (2025) | ≈ **€7.0 billion** (retail €5.3 bn, online €1.5 bn). Services such as grooming are **not** counted, so the service market is extra | ZZF/IVH 2025 (same) |
| Registered (taxed) dogs in Berlin | 111,000 (2019) → **131,440 (2023)**, +18% in five years | [Bund der Steuerzahler](https://steuerzahler.de/aktuelles/detail/immer-mehr-hunde-in-berlin/), [Berliner Kurier/dpa](https://www.berliner-kurier.de/berlin/trotz-weniger-steuereinnahmen-berlin-hat-immer-mehr-hunde-li.2203562) |
| Full groom price, small dog | €55–70 | [myPOS guide to opening a dog salon (2026)](https://www.mypos.com/de-de/blog/geschaftsratgeber/hundesalon-eroffnen-in-deutschland-voraussetzungen-kosten-und-schritt-fur-schritt-plan) |
| Full groom price, large dog | €80–130+ | myPOS (same) |
| Dog groomer salary (40 h) | median **€34,430** gross/year in Germany, **€33,198** in Berlin | [gehalt.de](https://www.gehalt.de/beruf/hundefriseur) |
| Training | "Hundefriseur" is **not a state-recognised occupation**; most groomers are self-employed | gehalt.de, myPOS |

Raw table: [`data/raw/germany_pet_market_2025.csv`](../data/raw/germany_pet_market_2025.csv) and [`data/raw/berlin_registered_dogs.csv`](../data/raw/berlin_registered_dogs.csv).

**Reading:** demand is growing (more dogs, more "doodle"-type breeds that need a cut every 6–8 weeks), but the business is **capacity-bound**: a groomer can do about 4–5 dogs a day, and good groomers are scarce because there is no formal training path. Every hour a groomer spends on the phone, or every slot that stays empty, is revenue that cannot be made up.

## 3. The problem, with numbers

### Problem A: groomers and front desk drown in messages
In a salon, the person holding the clippers is often the person who has to answer the phone. Customers write on WhatsApp, Instagram, email and the web form, mostly with the same questions.

| Number | Value | Source / label |
|---|---|---|
| Inbound messages and calls, whole chain | **≈ 49,000 per year, ≈ 19 per salon per open day** | synthetic (`inbound_messages.csv`) |
| Messages that are routine (booking, price, availability, reschedule) | **82%** | synthetic |
| Messages arriving outside opening hours | **22%**; after-hours calls are simply missed (≈ 3,300 a year) | synthetic |
| Median first reply on written channels | **≈ 1.7 hours**; 68% wait more than 1 hour | synthetic |
| Staff time spent handling messages | **≈ 4,100 hours a year** (≈ 2.5 FTE) at 2.5–7.5 min each | estimate (own timing of typical WhatsApp replies) |
| Messages answered within 1 hour that become a booking | 42% vs 25% when slower | synthetic, direction supported by Zenoti survey below |
| Salon clients who did **not book** because the salon was hard to reach | **71%** of regulars (US survey) | [Zenoti 2025](https://www.zenoti.com/en-uk/thecheckin/salon-booking-survey-data) |
| Clients who need to manage bookings outside business hours | 35% (US survey) | Zenoti 2025 |
| Clients comfortable or open to an AI receptionist | 79% (41% very comfortable + 38% open) | Zenoti 2025 |

### Problem B: no-shows and late cancellations empty the grooming table
| Number | Value | Source / label |
|---|---|---|
| No-show rate, hair salons & barbers | 15–25% (vendor range) | [SimplyBook.me 2026](https://simplybook.me/en/blog/cost-of-no-shows), [SchedulingKit](https://schedulingkit.com/hub/industry-guides/average-no-show-rates-by-industry) |
| Revenue lost to cancellations, hair & beauty | ≈ 7% of monthly revenue (UK) | [Fresha 2025](https://www.fresha.com/blog/cancellations-cost-study) |
| Cancellations with < 24 h notice | 62% (UK) | Fresha 2025 |
| Fellwerk: no-shows + late cancellations | **7.6% + 4.7% = 12.3%** of appointments | synthetic (deliberately below the salon range: dog owners plan ahead more) |
| Fellwerk: revenue lost | **≈ €253,000 a year** | synthetic |
| Fellwerk: lost-slot rate with vs without a reminder (pre-booked only) | 9.3% vs 14.6% | synthetic; reminders are sent by hand for only 36% of bookings today |
| Effect of SMS reminders | −29% to −39% no-shows (vendor claim, no study cited) | SimplyBook.me; Cochrane review shows reminders help in healthcare (via SchedulingKit) |

### Problem C: the groomer shortage
No recognised training, median pay around €34k, mostly self-employed groomers (gehalt.de). Fellwerk can't solve the shortage with AI, but it can **give each groomer's hours back to grooming**. That is the angle Chleo will accept: AI does the admin, never the dog.

## 4. Data used

| File | What | Label |
|---|---|---|
| `data/raw/germany_pet_market_2025.csv` | Market, salary, price and survey figures above | **real** (public sources) |
| `data/raw/berlin_registered_dogs.csv` | Taxed dogs in Berlin 2019–2023 | **real** |
| `data/synthetic/salons.csv` | The 10 Fellwerk salons | synthetic |
| `data/synthetic/price_list.csv` | Services × dog size, price and duration | **estimate** (from Berlin price lists, range above) |
| `data/synthetic/appointments.csv` | 32,108 appointments, Dec 2025–Nov 2026 | synthetic |
| `data/synthetic/inbound_messages.csv` | 49,247 messages/calls with category, channel, response time | synthetic |
| `data/synthetic/enquiry_test_set.csv` | 25 hand-written customer messages with the correct label | synthetic, hand-labelled |

No real customer or company data is used (course rule). Synthetic data is generated by [`scripts/generate_synthetic_data.py`](../scripts/generate_synthetic_data.py) with a fixed seed; every assumption is a named constant in that script.

## 5. Limits of this research
- Several behaviour figures come from **salon-software vendors** (Zenoti, Fresha, SimplyBook.me) and from hair/beauty, not dog grooming. They show direction, not exact size.
- No public German dataset of grooming appointments exists, hence the synthetic data.
- Next step for the real business: 10-minute calls with 3–5 Berlin salon owners to check message volume and no-show rate.
