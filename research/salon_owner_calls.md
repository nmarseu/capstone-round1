# Salon-owner calls: turning synthetic numbers into real ones

**Why:** most problem numbers in this project are synthetic by design (see `sector_research.md`). Ten-minute calls with **3–5 Berlin dog-grooming salon owners** give the first real ones, and test the biggest risk in the timeline: *"booking tool has no usable API"* (Plan B in [`timeline_estimate.md`](../cost_estimation/timeline_estimate.md#risks-to-the-timeline)).

**How:** 10 minutes by phone or in person, no recording, no names in the repo (salon A–E). Say up front: *"I'm researching how grooming salons handle bookings, for a course project and because I'm thinking of opening a salon myself. No sales pitch."*

## The questions (in this order)
| # | Question | What it checks | Our assumption today |
|---|---|---|---|
| 1 | **Which booking tool do you use?** (paper, Google Calendar, Shore, Planity, Treatwell, SimplyBook.me, Salonized, other) | Can we read live free slots at all? | A cloud booking tool |
| 2 | **Can it export or share your free slots?** (API, Google Calendar sync, CSV export, iCal link, nothing) | **Biggest risk:** live slots for the booking assistant (M2) | API or at least a nightly export |
| 3 | How do customers reach you, roughly in %? (phone, WhatsApp, Instagram, email, online booking) | Which channel M2 starts on | WhatsApp + phone lead |
| 4 | How many messages or calls a day? How many come when you're closed or busy with a dog? | M2 volume and after-hours share | ≈ 19 per salon per day, 22% after hours |
| 5 | Of 100 booked appointments, how many are no-shows or cancel less than 24 h before? | M1 value | 8.1% + 4.5% = 12.7% |
| 6 | Do you send reminders? How (SMS, WhatsApp, by hand)? Do you keep a waitlist? | M1 starting point | Reminders for 36% of bookings, no structured waitlist |
| 7 | Which weekdays are full and which are quiet? Do you turn people away on Saturdays? | M3 value, and whether steering flexible customers to Tue/Wed makes sense | Sat ≈ 96% booked, Tue/Wed ≈ 76% |
| 8 | If a customer says "any day is fine", would you offer them a quiet weekday first? Would they accept? | Whether the Round 2 staffing rule works with real customers | Yes, for most flexible customers |
| 9 | When would you send a customer to the vet instead of grooming? | The Round 2 vet rule (vet only for skin, wounds, illness) | Matted or anxious dogs are groomer work |
| 10 | Would you let software draft replies that you approve with one click? What would worry you? | Adoption risk | Yes, if nothing is sent without approval |

## Answers (fill in after each call)
| Salon | District | Booking tool | Free-slot export? | Channels | Msgs/day | No-show + late cancel | Reminders / waitlist | Full / quiet days | Flexible → quiet day OK? | Vet threshold | Would use drafts? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | | | | | | | | | | | |
| B | | | | | | | | | | | |
| C | | | | | | | | | | | |
| D | | | | | | | | | | | |
| E | | | | | | | | | | | |

## What we do with the answers
- **Q1–2:** if most tools can export free slots → keep the live-slot design. If not → Plan B (nightly export to a sheet, as in the POC) becomes Plan A, and we say so in the timeline.
- **Q4–7:** replace the synthetic assumption in `scripts/generate_synthetic_data.py` with the real range (labelled "interview, n = 5") and re-run the dashboard.
- **Q8–9:** keep, adjust or drop the Round 2 staffing and vet rules.
- **Q10:** shapes the pilot's human-in-the-loop design and training.
