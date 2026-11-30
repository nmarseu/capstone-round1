# No-show risk model (Module 1)

**Data:** synthetic appointments (pre-booked only), train Dec 2025–Aug 2026 (23,017 rows),
test Sep–Nov 2026 (7,564 rows, kept aside).
**Model:** logistic regression. Chosen on purpose: each factor has one visible weight, so
Chleo and the salon managers can see *why* a booking is flagged. No personal data beyond
booking facts; no customer is refused service because of a score.

## How good is it (test set)
- AUC: **0.62** (0.5 = coin flip, 1.0 = perfect)
- The **20% riskiest bookings** hold **31%** of the revenue lost to no-shows.

| Risk group | Appointments | No-show rate | Revenue lost to no-shows (EUR) |
|---|---|---|---|
| Low (50%) | 3,782 | 6.2% | 14,785 |
| Medium (30%) | 2,274 | 9.3% | 13,953 |
| High (20%) | 1,508 | 13.5% | 13,040 |

## What drives the risk (largest weights first; + = more risk)
| Factor | Weight |
|---|---|
| lead_time_bucket_30+ d | +0.67 |
| is_new_customer_True | +0.66 |
| reminder_sent_True | -0.63 |
| prior_no_show_yes | +0.50 |
| booking_channel_instagram_dm | +0.43 |
| lead_time_bucket_15-30 d | +0.28 |
| booking_channel_website_form | +0.19 |
| dog_size_M | +0.19 |
| booking_channel_phone | -0.13 |
| weekday_Thursday | +0.13 |

## How it is used
High-risk booking → extra reminder 24 h before + one-tap confirm. No confirmation by 18:00
the day before → slot is offered to the waitlist. **A person can always override.**
Caveat: trained on synthetic data; must be retrained on real Fellwerk bookings in the pilot.
