# Sector research: dog grooming in Germany

## 1. Sector and company

| | |
|---|---|
| **Sector** | Pet services: dog grooming salons (Hundesalons), Germany |
| **Company** | **Fellwerk** (invented name), a chain of **10 dog grooming salons**, head office in **Berlin** |
| **Locations** | 5 in Berlin (Prenzlauer Berg, Friedrichshain, Kreuzberg, Charlottenburg, Steglitz), plus Potsdam, Hamburg, Leipzig, Munich and Cologne |
| **Size** | **~55 people → Medium (50–250)**: ~34 groomers (many part-time, ≈ 27 FTE), ~14 front-desk staff and assistants, 7 at head office (CEO Chleo, operations, marketing, bookkeeping, one person who "does the IT") |
| **Revenue** | ≈ €1.79 M per year, ≈ 28,100 grooms, average ticket ≈ €64 (synthetic, see `data/`) |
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

**Reading:** demand is growing (more dogs, more "doodle"-type breeds that need a cut every 6–8 weeks), but the business is **capacity-bound**: a groomer can do about 4–5 dogs a day, and good groomers are scarce because there is no formal training path. Every empty slot, every unanswered booking request and every idle Tuesday hour is revenue that cannot be made up.

## 3. The problem, with numbers

**In one line:** demand is growing, but Fellwerk's scarce groomer capacity leaks away in three places: **empty slots**, **bookings that never happen**, and **groomer hours in the wrong place**. Each leak maps to one AI module (`use_cases.md`).

### Leak 1: booked slots that stay empty → M1 Fill every slot
| Number | Value | Source / label |
|---|---|---|
| No-show rate, hair salons & barbers | 15–25% (vendor range) | [SimplyBook.me 2026](https://simplybook.me/en/blog/cost-of-no-shows), [SchedulingKit](https://schedulingkit.com/hub/industry-guides/average-no-show-rates-by-industry) |
| Revenue lost to cancellations, hair & beauty | ≈ 7% of monthly revenue (UK) | [Fresha 2025](https://www.fresha.com/blog/cancellations-cost-study) |
| Cancellations with < 24 h notice | 62% (UK) | Fresha 2025 |
| Effect of SMS reminders | −29% to −39% no-shows (vendor claim) | SimplyBook.me; Cochrane review: reminders help in healthcare (via SchedulingKit) |
| Fellwerk: no-shows + late cancellations | **8.1% + 4.5% = 12.7%** of booked slots | synthetic (deliberately below the salon range: dog owners plan ahead more) |
| Fellwerk: revenue lost | **≈ €260,000 a year** (of €1.79 M) | synthetic |
| Fellwerk: slots lost with vs without a reminder | 9.7% vs 15.1% (reminders sent by hand for only 36% of bookings) | synthetic |
| Fellwerk: no-show rate, 20% riskiest vs 50% safest bookings (risk model) | **13.5% vs 6.2%** | synthetic + model (`models/no_show_model_report.md`) |
| Fellwerk: customers not back for 12+ weeks | **2,737 (37%)** | synthetic |

### Leak 2: bookings that never happen → M2 24/7 booking assistant
| Number | Value | Source / label |
|---|---|---|
| Inbound messages and calls, whole chain | **≈ 49,300 per year**, ≈ 19 per salon per open day | synthetic (`inbound_messages.csv`) |
| Routine messages (booking, price, free slot?, reschedule) | **82%** | synthetic |
| Messages when salons are closed | **22%**; 3,313 after-hours calls missed | synthetic |
| Median first reply on written channels | **1.7 hours** | synthetic |
| Staff time on messages | **≈ 4,100 hours a year** (≈ 2.5 FTE) at 2.5–7.5 min each | estimate (own timing of typical WhatsApp replies) |
| Booking rate: reply < 1 h vs slower | 42% vs 25% | synthetic, direction supported by Zenoti below |
| Salon regulars who did **not book** because the salon was hard to reach | **71%** (US survey) | [Zenoti 2025](https://www.zenoti.com/en-uk/thecheckin/salon-booking-survey-data) |
| Clients who need to manage bookings outside business hours | 35% (US survey) | Zenoti 2025 |
| Clients comfortable with or open to an AI receptionist | 79% (US survey) | Zenoti 2025 |

### Leak 3: groomer hours in the wrong place → M3 Smart staffing
| Number | Value | Source / label |
|---|---|---|
| Groomer training | **Not a state-recognised occupation**; most groomers self-employed | [gehalt.de](https://www.gehalt.de/beruf/hundefriseur), myPOS |
| Groomer median salary | €34,430 (DE), €33,198 (Berlin) | gehalt.de |
| Fellwerk: share of groomer time booked, by weekday | **Sat 96%**, Fri 88%, Thu 81%, **Tue/Wed 76%** | synthetic (booked minutes ÷ 7.5 h per FTE) |
| Fellwerk: salon-days overbooked (customers turned away) | **23%** | synthetic |
| Fellwerk: salon-days under 70% busy (groomers idle) | **27%** | synthetic |

**Why AI and not just "hire more groomers":** there are not enough groomers to hire, so the only lever is to use every hour of the ones Fellwerk has.

## 4. Data used

| File | What | Label |
|---|---|---|
| `data/raw/germany_pet_market_2025.csv` | Market, salary, price and survey figures above | **real** (public sources) |
| `data/raw/berlin_registered_dogs.csv` | Taxed dogs in Berlin 2019–2023 | **real** |
| `data/synthetic/salons.csv` | The 10 Fellwerk salons | synthetic |
| `data/synthetic/price_list.csv` | Services × dog size, price and duration | **estimate** (from Berlin price lists, range above) |
| `data/synthetic/appointments.csv` | 32,215 appointments, Dec 2025–Nov 2026 (incl. customer history) | synthetic |
| `data/synthetic/free_slots.csv` | Free slots in the booking calendar, 1–5 Dec 2026 (for the booking assistant) | synthetic |
| `data/synthetic/no_show_risk_test.csv` | Test-month bookings with model risk score | synthetic + model output |
| `data/synthetic/inbound_messages.csv` | 49,317 messages/calls with category, channel, response time | synthetic |
| `data/synthetic/enquiry_test_set.csv` | 25 hand-written customer messages with the correct label | synthetic, hand-labelled |

No real customer or company data is used (course rule). Synthetic data is generated by [`scripts/generate_synthetic_data.py`](../scripts/generate_synthetic_data.py) with a fixed seed; every assumption is a named constant in that script.

## 5. Limits of this research
- Several behaviour figures come from **salon-software vendors** (Zenoti, Fresha, SimplyBook.me) and from hair/beauty, not dog grooming. They show direction, not exact size.
- No public German dataset of grooming appointments exists, hence the synthetic data.
- The no-show model is trained on synthetic data; its quality (AUC 0.62) says the method works, not what it will achieve on real data.
- Next step for the real business: 10-minute calls with 3–5 Berlin salon owners to check message volume, no-show rate, weekday load and **which booking tool they use and whether it can export free slots**. Questions and answer sheet: [`salon_owner_calls.md`](salon_owner_calls.md).
