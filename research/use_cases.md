# Use cases

Three small AI tools. Each one does **one job**, plugs into tools Fellwerk already uses (WhatsApp Business, email, the booking calendar) and keeps a person in charge.

## UC1 ⭐ Enquiry triage + reply drafts (Round 1 POC)

| | |
|---|---|
| **Problem** | ≈ 49,000 messages a year, 82% routine, median reply 1.7 h, ≈ 4,100 staff hours |
| **What the AI does** | Reads each incoming message, sorts it into 7 categories (booking, price, reschedule/cancel, availability, breed/coat, complaint, other), pulls out breed, dog size and salon, and **drafts a reply** in German or English using the real price list |
| **What the human does** | Front desk reads the draft, edits, sends. Books the slot in the calendar. Complaints and health questions are flagged `needs_human` and go straight to the salon manager |
| **Built as** | n8n workflow (`n8n/workflow.json`) + LangSmith test of 25 labelled messages (`langsmith/`) |
| **Success (pilot)** | Draft ready in < 10 s; ≥ 85% correct category; 0 invented prices; ≥ 80% of drafts sent with small or no edits; median first reply < 15 min in opening hours |
| **Value** | ≈ 50% of handling time saved → ≈ 2,000 h/year; more bookings from faster replies (see `cost_analysis.md`) |

## UC2 Smart reminders and rebooking nudges

| | |
|---|---|
| **Problem** | 12.3% of slots lost to no-shows and late cancellations (≈ €253k/year); reminders are sent by hand for only 36% of bookings; dogs with cut coats need a visit every 6–8 weeks but owners forget |
| **What the AI does** | A simple rule decides **when** (48 h before, and 6 weeks after the last cut). The AI writes a **short, personal message** ("Bruno's last cut was 6 weeks ago...") in the customer's language, with a one-tap confirm/reschedule link |
| **What the human does** | Salon manager approves the message templates once; customers can opt out; rescheduling is done by staff |
| **Success** | Lost-slot rate from 12.3% to < 9%; rebooking within 10 weeks up 10 points |
| **Why AI and not a fixed template** | Templates feel robotic; personal details (dog name, last service, groomer) make people reply. The decision logic stays a simple rule, not a black box |

## UC3 Groom report card for owners

| | |
|---|---|
| **Problem** | Owners want to know how their dog was; groomers notice things (matting, red skin, nervousness) but have no time to write them down |
| **What the AI does** | Groomer speaks 20 seconds into the phone or ticks 5 boxes; the AI turns it into a friendly report card with care tips and the recommended next visit |
| **What the human does** | Groomer checks and sends. Anything health-related is phrased as "please ask your vet", never a diagnosis |
| **Success** | ≥ 60% of grooms get a report card; Google review rating up; more rebookings |

## Why these fit a 10-salon, ~55-person company

- **Small investment**: tens of euros per month in AI calls, no new IT system (see `cost_analysis.md`).
- **No IT department needed**: n8n + WhatsApp/email + Google Sheets can be run by the one "IT person" at head office, with a freelancer for setup.
- **Human in the loop everywhere**: nothing goes to a customer without a person seeing it. This is what makes Chleo trust it.
- **Same pattern three times** (message in → AI draft → person approves), so staff learn it once.
- **Directly tied to the two real constraints**: groomer time is scarce, and empty slots can't be sold again.

## Priority
UC1 first (biggest volume, easiest to measure, feeds UC2 because reschedule requests are already sorted). UC2 in the pilot's second half. UC3 later, after the pilot proves staff trust the drafts.
