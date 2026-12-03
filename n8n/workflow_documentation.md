# n8n workflow documentation

**Files:** [`workflow.json`](workflow.json) (production: Google Sheets + Gmail nodes, for n8n with Google sign-in), [`workflow_appsscript.json`](workflow_appsscript.json) (the same production flow for n8n servers without Google sign-in, like the bootcamp server: Sheets and Gmail are reached through a small Google Apps Script, [`apps_script_sheet_api.gs`](apps_script_sheet_api.gs)) and [`workflow_demo.json`](workflow_demo.json) (same flow, runs with only an OpenAI credential). Both are built by [`scripts/build_n8n_workflow.py`](../scripts/build_n8n_workflow.py) from the same prompt and rules as [`scripts/enquiry_assistant.py`](../scripts/enquiry_assistant.py), so the LangSmith test measures what n8n runs.

**Round 2: one workflow for the whole AI operations layer.** The booking assistant (M2) now also does part of the staffing (M3) and waitlist (M1) jobs:
- **M2 booking assistant:** a message comes in on WhatsApp, Instagram, email or the web form → the AI understands it, proposes up to 3 **real** free slots and one fitting add-on, and drafts the reply → rule checks → the draft lands in the front-desk queue.
- **M3 staffing:** the salon's free slots are ranked by how busy that weekday is (from 12 months of bookings). A **flexible customer** ("egal welcher Tag", "any day next week") gets **Tue/Wed first, Saturday last**, so Saturday stays for people who can only come then. Every requested weekday is saved in the `drafts` tab as a demand signal for the staffing forecast.
- **M1 waitlist:** "cancel tomorrow's 9am" **frees that slot** and drafts an offer for the first matching person on the waitlist (same salon, fitting day, oldest first), saved in the `waitlist_offers` tab.
- **Vet rule:** a vet is mentioned only for skin, wounds or illness. Matted, anxious and first-time dogs are groomer work.
- **M3 weekly staffing plan (second trigger, every Monday 7:00):** reads the last 8 weeks of bookings per salon and weekday (`recent_demand` tab), keeps each salon's paid groomer hours, moves them to the days customers book (e.g. *5 h Wed → Sat*), flags salons that need a floater groomer, saves the plan to the `staffing_plan` tab and emails it to the managers. Same rule as [`scripts/staffing_plan.py`](../scripts/staffing_plan.py) (checked: identical output for all 50 salon-days). Suggestion only: managers build the rota.
- **M3 rota by name (same Monday run):** the plan becomes *who works which day* from the `employees` tab (38 fictional groomers: days per week, skills, a day they never work). Busiest day first, shifts go to whoever has the most days left; each day keeps a large-dog groomer; floater hours become an "open shift" on the busiest days. Saved to the `rota` tab and added to the email, e.g. *Sat: Greta, Fabian, Zoe, Ali (4 × 8.75 h) + open shift 8 h*.
- **M1 rebooking reminders (third trigger, every day 8:00):** dogs whose last visit was **four weeks ago** (`dogs` tab, 7,456 dogs), with reminder consent and nothing booked yet, get a reminder draft in the owner's language with two free slots that fit the dog's size, quietest day first. Template text, no AI. Saved to the `reminders` tab for the front desk to send (36 drafts on 1 Dec).
- **Error paths:** an empty or one-word message, an unreachable calendar, an OpenAI failure, or a booking request without salon or dog → a row in the `error_log` tab (what was missing, what happens next) + the manager alert. A booking request with missing info still gets a draft, and the draft must ask for the missing piece (otherwise it is flagged).
- **Booking landing page:** [`docs/index.html`](../docs/index.html) (GitHub Pages). Customers pick a salon, their dog and a real free slot (quiet days marked); the form posts to the same webhook, so it goes through the same assistant and checks. When the customer picked a slot on the form, the slot is **booked at once** (see Schedule below) and the draft in the sheet is the **booking confirmation** for exactly that slot ("you're booked: … See you then!"), status "CONFIRMATION DRAFT – slot booked (bookings tab), front desk sends this". If the slot is gone meanwhile, the message is flagged for a person and nothing is booked.
- **Schedule (`bookings` tab):** the salon's appointments, one row per dog with date, time and **groomer name**. A landing-page booking picks the groomer from this week's `rota` (works that weekday, has no dog at that time, a groomer with the "large dogs" skill for size L, fewest dogs that day first; rule in [`code/assign_groomer.js`](code/assign_groomer.js)), adds the row and **deletes the slot from `free_slots`**, so it disappears from the booking page and from the AI's slot list. In the Apps Script version this is one locked call, so two customers can't get the same slot (the second gets an `error_log` row `slot_taken`). A cancellation with a known time sets the booking to "CANCELLED – slot back in free_slots" and adds the slot to `free_slots` again. A one-time trigger, **Load existing bookings (once)**, fills the tab with 746 synthetic appointments for 1–5 Dec ([`scripts/build_bookings.py`](../scripts/build_bookings.py)): every working groomer has a dog at every time, except where a slot is still free.
- **Times always in the draft:** if the AI proposes slots but its draft only says "tell us which slot suits you", the Parse node adds the times from the calendar (quiet days first). This happens after the AI step, so the LangSmith numbers are unchanged.

**Pilot rule: nothing is sent automatically.** The one automatic step is code, not AI: a slot the customer picks on the booking page is entered in the schedule, and a cancellation frees it. Code does the deterministic parts (find the salon, rank slots, checks, waitlist match); the AI only understands the message and writes the draft.

```
New message (webhook) → Get free slots → Get weekday load → Get waitlist → Prepare message → Empty message? ─yes→ Fallback ─┐
                                                                                                   │no                       │
                                                                                                   ▼                         ▼
                                                    AI booking assistant (OpenAI) ─error→ Fallback ──→ Save draft to sheet ─┬→ Slot freed? ─yes→ Waitlist offer row (M1) → Save waitlist offer
                                                                   │ok                                  ▲                  │
                                                                   ▼                                    │                  └→ Needs a person? ─yes→ Alert salon manager (Gmail) + Reply to caller
                                               Parse + checks + staffing + waitlist ────────────────────┘                                   └no──→ Reply to caller
```

## What each node does
| # | Node | Type | What it does |
|---|---|---|---|
| 1 | **New message (webhook)** | Webhook, POST `/fellwerk-enquiry` | Receives `{"message": "...", "channel": "whatsapp", "salon_id": "BER-PB"}`. `salon_id` is optional: in production the WhatsApp number of a known customer gives their salon. |
| 2 | **Get free slots** | Google Sheets, tab `free_slots` (runs once) | Free calendar slots (salon, weekday, date, start, max dog size). In production: the booking tool's API or a nightly export. |
| 3 | **Get weekday load** | Google Sheets, tab `weekday_load` (runs once) | **M3 signal:** % of groomer time booked per salon and weekday (`data/synthetic/weekday_load.csv`, built by `scripts/build_m3_inputs.py`). |
| 4 | **Get waitlist** | Google Sheets, tab `waitlist` (runs once) | **M1:** customers waiting for an earlier slot (salon, dog, preferred days, language, date added). |
| 5 | **Prepare message** | Code | Drops slots on past days. Finds the salon (customer record or words like "Kreuzberg", "Köln"), keeps **only that salon's slots** ranked **quietest day first** with a "quiet/busy day" tag, and builds the system prompt (rules + price list + salons + these slots). |
| 6 | **Input problem?** | IF | Empty or one-word text (sticker, voice note), or the calendar could not be read: skips the AI, goes to manual handling and the error log. |
| 7 | **AI booking assistant (OpenAI)** | HTTP Request → `gpt-4o-mini`, JSON mode, temperature 0.2 | Returns category, breed, size, dog name, salon, language, **requested_day** (weekday or "flexible"), **proposed_slots**, **cancelled_date/time**, upsell, `needs_human` and the draft. Retries once; on error it uses the error output. |
| 8 | **Parse + checks + staffing + waitlist** | Code | **Rule checks, not AI grading AI:** unknown category; € amount not on the price list; slot not in the calendar; draft says booked/confirmed/cancelled; draft says "no slots" although the salon has some; vet mentioned without a health reason. **M3:** a flexible customer's slots are re-ordered quietest day first. **M1:** a cancellation with a time becomes a freed slot, matched to the waitlist, with a drafted offer. |
| 9 | **Fallback: manual handling** | Code | AI failed or input problem: the message is still saved, status "MANUAL – no AI draft", `error_type` set. **No message is ever lost.** A landing-page booking with a picked free slot is still booked and confirmed from the form (it needs no AI). |
| 10 | **Save draft to sheet** | Google Sheets, append to `drafts` | One row per message: the front desk's queue, plus the demand log (`requested_day`) for M3. |
| 11 | **Slot freed?** | IF | True when a cancellation freed a slot. |
| 12 | **Waitlist offer row (M1)** | Code | Picks the columns for the waitlist tab. |
| 13 | **Save waitlist offer** | Google Sheets, append to `waitlist_offers` | Freed slot, waitlist customer, dog and the drafted offer. The front desk confirms the cancellation, then sends it. |
| 14 | **Needs a person?** | IF | True when any check or the AI flagged the message (complaints, health, matted coats, anxious dogs, invented prices or slots, wrong wording, AI errors). |
| 15 | **Alert salon manager (email)** | Gmail | Sends the message, why it was flagged, the (unsent) draft and any freed slot. |
| 16 | **Reply to caller** | Respond to Webhook | Returns category, salon, requested day, slots, upsell, freed slot, waitlist status, flags and draft as JSON. |
| 17 | **Every Monday 7:00** | Schedule trigger | Starts the weekly staffing plan (M3). |
| 18 | **Get recent demand** | Sheet tab `recent_demand` | Booked groomer hours per salon and weekday, last 8 weeks, plus groomer FTE and grooming tables. |
| 19 | **Staffing plan (M3)** | Code | Same paid hours, spread by demand in whole hours (min 7.5 h, max tables × 10 h a day); moves like "3 h Tue → Sat"; floater flag when demand needs more than the paid hours at 85% busy. |
| 20 | **Save staffing plan** | Sheet, append to `staffing_plan` | One row per salon and weekday: booked hours, current and suggested hours, busy % before/after, moves. |
| 21 | **Email staffing plan** | Gmail (once) | One email with the moves and the rota by name for all 10 salons. |
| 22 | **Get employees** | Sheet tab `employees` | Groomers per salon: days per week, contract hours, skills, a day they never work. |
| 23 | **Rota by name (M3)** | Code | Plan → names per day (same rule as `rota_salon()` in `scripts/staffing_plan.py`). |
| 24 | **Save rota** | Sheet, append to `rota` | One row per groomer: hours on Tue…Sat ("off" on free days), planned vs contract hours; plus an "open shift" row where a floater is needed. |
| 25 | **Error or missing info?** | IF | True when the message had an input problem, the AI failed, or a booking request missed salon or dog. |
| 26 | **Error log row** / **Save to error log** | Code + Sheet, append to `error_log` | Time, channel, error type, what was missing, the message, contact and what happens next. |
| 27 | **Every day 8:00** → **Settings (daily)** | Schedule trigger + Set | Starts the reminders; `run_date` (today) can be changed for a demo. |
| 28 | **Get dogs due** | Sheet tab `dogs`, filtered to `last_visit` = 28 days ago | The dog database: one row per dog (name, owner, breed, size, salon, last visit, usual interval, favourite weekday, channel, consent, next booking). |
| 29 | **Get free slots (daily)** / **Get weekday load (daily)** | Sheet tabs | Same calendar and weekday load as the booking branch. |
| 30 | **Rebooking reminders (M1)** | Code | Same rule as [`scripts/rebooking_reminders.py`](../scripts/rebooking_reminders.py) (checked on 3 days: identical drafts). |
| 31 | **Save reminders** | Sheet, append to `reminders` | One draft per dog: offered slots, text, channel, status "DRAFT – front desk sends". |
| 32 | **Book the slot?** | IF | True for a landing-page booking whose picked slot is still free (status starts with CONFIRMATION). |
| 33 | **Booking row** | Code | Salon, date, weekday, time, dog, breed, size, service, customer, contact, status "BOOKED – confirmation draft in the drafts tab". |
| 34 | **Get rota** / **Get bookings** → **Assign groomer** | Sheet tabs + Code | Groomer for that slot (rule above). Apps Script version: one call **Book slot + assign groomer** (`action: book`). |
| 35 | **Save booking** / **Remove free slot** | Sheet: append to `bookings`, delete the row in `free_slots` | The schedule gets the dog; the calendar loses the slot. |
| 36 | **Get bookings (cancel)** → **Find cancelled booking** → **Mark booking cancelled** / **Put slot back** | Sheet + Code | After **Slot freed?**: the booking becomes CANCELLED and the slot is free again. Apps Script version: one call **Cancel booking + free the slot** (`action: cancel`). |
| 37 | **Load existing bookings (once)** → **Download bookings.csv** → **Parse** → **Save existing bookings** | Manual trigger + HTTP + Code + Sheet | Set-up: the demo week's existing appointments. Apps Script version: **Settings (set-up)** → **Load bookings.csv into the sheet** (`action: import_csv`, refused once the tab has rows). |
| — | Sticky notes | Note | Explain the flow inside n8n. |

## Set-up (≈ 10 minutes)
1. Import `workflow.json`.
2. Create credentials: **OpenAI** (API key), **Google Sheets** (OAuth), **Gmail** (OAuth); select them in the OpenAI, Sheets and Gmail nodes.
3. Make a Google Sheet with five tabs: `free_slots`, `weekday_load`, `waitlist` (paste the CSVs with the same names from `data/synthetic/`), `drafts` and `waitlist_offers` (header row only, see the columns in the Parse and Waitlist offer row nodes). Put its URL in the five Sheets nodes (the file points to the private Fellwerk sheet used for the Round 2 run).
4. In the Gmail node change `salon-manager@example.com` to a real address.
5. Click *Execute workflow* and send:
```bash
curl -X POST https://<your-n8n>/webhook-test/fellwerk-enquiry \
  -H "Content-Type: application/json" \
  -d '{"message":"Guten Morgen, Bella (Shih Tzu) braucht einen Schnitt, gerne Potsdam, egal welcher Tag nächste Woche.","channel":"whatsapp"}'
```
Expected: category `booking_request`, salon `POT-01`, requested day `flexible`, first slots on **Wednesday/Tuesday** (Potsdam's quietest days), not Saturday. A cancellation test: `{"message":"Hi! Need to cancel tomorrow's 9am for Coco, sorry","channel":"whatsapp","salon_id":"BER-PB"}` → freed slot `BER-PB 2026-12-01 09:00`, waitlist offer for the first matching customer. More test messages: `data/synthetic/enquiry_test_set.csv`.

### Set-up without Google sign-in in n8n (bootcamp server)
The bootcamp n8n has no "Sign in with Google" for Sheets and Gmail. [`workflow_appsscript.json`](workflow_appsscript.json) is the same flow with one extra **Settings** node; the five Sheets nodes and the Gmail node are HTTP calls to a Google Apps Script web app bound to the sheet:
1. In the Google Sheet: *Extensions → Apps Script*, paste [`apps_script_sheet_api.gs`](apps_script_sheet_api.gs), save; *Deploy → New deployment → Web app*, execute as **Me**, access **Anyone**; authorize; copy the web app URL.
2. In n8n: import `workflow_appsscript.json`, paste the URL into **Settings**, **Settings (weekly)**, **Settings (daily)** and **Settings (set-up)**, pick the OpenAI credential, save, activate.
The script can only read the input tabs (`free_slots`, `weekday_load`, `waitlist`, `recent_demand`, `dogs`, `employees`, optionally filtered by one column), append to the output tabs (`drafts`, `waitlist_offers`, `staffing_plan`, `rota`, `reminders`, `error_log`, `bookings`), book or cancel a slot (`book` / `cancel`, under a lock), refill `dogs` / `employees` from this repository's CSV (and fill `bookings` once), and send the alert to the sheet owner's Gmail; customer text is never written as a formula.

## Why it is built this way
- **Human in the loop:** the workflow ends at a draft, also for cancellations and waitlist offers. There is no "book" or "send" node on purpose for the pilot. After the pilot, a "confirm simple bookings" branch can be added for unflagged messages from known customers.
- **Grounded:** prices and slots come from data, not from the model's imagination, and both are checked after the AI answers.
- **Transparent:** every row shows what the AI read, what it proposed, why it was flagged and how many tokens it used; the Python twin is traced in LangSmith.
- **Boring failures handled:** empty message, missing key, OpenAI down → the message still lands in the queue.
- **GDPR:** only the message text is sent to OpenAI (no phone number or name fields); retention: delete after 90 days.

## Tested: the production version runs (Round 2, 1 Dec 2026)
Run on the Ironhack bootcamp n8n with [`workflow_appsscript.json`](workflow_appsscript.json): **real Google Sheet** (free slots, weekday load and waitlist read live; drafts and waitlist offers written) and **Gmail** alert. The bootcamp server has no "Sign in with Google" and returns a server error for every production webhook, so the run used test mode (*Execute workflow*, then a POST to `/webhook-test/fellwerk-enquiry-gs`), one message per run. Full record: [`test_run_2026-12-01_production.json`](test_run_2026-12-01_production.json).

| Test message | Result | Shows |
|---|---|---|
| "Bella (Shih Tzu) … Potsdam, **egal welcher Tag** nächste Woche" | `booking_request`, POT-01, requested day `flexible`, slots **Wed 10:30, Tue 13:30, Tue 15:00** (Potsdam: Wed 64%, Tue 65%, Sat 83% booked); row in `drafts` | **M3:** flexible customers fill the quiet days, Saturday stays free |
| "Need to **cancel tomorrow's 9am** for Coco" (known customer, BER-PB) | freed slot **BER-PB 2026-12-01 09:00**; row in `waitlist_offers`: offer drafted for Felix / Luna (W013, oldest matching entry); reply no longer says "has been canceled" | **M1:** a cancellation refills a slot |
| "rote Stellen am Bauch und kratzt sich viel" | `breed_coat_question`, flagged for a person, vet suggested (skin = health reason); **Gmail alert** to the salon manager | vet rule + human in the loop |

Each run took ≈ 14 s (Apps Script calls ≈ 2 s each; the AI call ≈ 3 s) and ≈ 1,400–1,700 input tokens.

**Weekly staffing branch (M3), same day.** Started with *Execute workflow → Every Monday 7:00*. It read 50 rows from `recent_demand` (8 weeks of bookings) and wrote **50 rows to the `staffing_plan` tab** for the week of 2026-12-07, identical to `scripts/staffing_plan.py`. Examples: Prenzlauer Berg *5 h Wed → Sat; 2 h Thu → Fri; 1 h Tue → Fri*, floater +16 h/week; Munich *5 h Wed → Fri*, Friday busy 115% → 87%. The plan email is sent once per run (Gmail node).
*What went wrong first:* the append node sent all 50 rows at once and Apps Script kept only 12. Fix: the second run sent one row at a time (*Batching: 1 item, 300 ms*) and wrote all 50. Since then the plan, rota and reminder rows go in **one call** (`append_rows`, with a lock in the Apps Script), which is faster and cannot drop rows.

Screenshots: [`screenshots/02_production_run_green.png`](screenshots/02_production_run_green.png) (n8n run) and [`screenshots/03_gmail_alert.png`](screenshots/03_gmail_alert.png) (Gmail alert). The rows the run wrote to the Google Sheet are copied in the run record.

## Round 1: the demo version ran (30 Nov 2026)
Imported into the Ironhack bootcamp n8n instance and run with the test message above.

![Green run in the bootcamp n8n](screenshots/01_bootcamp_n8n_run_green.png)

- **Which file:** [`workflow_demo.json`](workflow_demo.json), the same flow and the same Code nodes and prompt as `workflow.json`, but with no Google sign-in needed: the calendar node holds the demo free slots, and "Save draft" / "Alert salon manager" show their result in the run instead of writing to Google Sheets / Gmail. Only an **OpenAI credential** is needed. `workflow.json` is the production version with Google Sheets + Gmail.
- **Path taken:** webhook → Get free slots (100 slots) → Prepare message → Empty message? = false → AI booking assistant = success → Parse + safety checks → Save draft → Needs a person? = false → Reply to caller. Fallback and the manager alert correctly stayed unused.
- **Answer (HTTP 200)**, full record in [`test_run_2026-11-30.json`](test_run_2026-11-30.json): category `booking_request`, salon `BER-KB`, slots `BER-KB 2026-12-01 12:00; 2026-12-01 15:00; 2026-12-02 09:00` (all real), upsell de-shedding treatment, no safety flags, status "DRAFT - staff must review before sending", German draft reply.
- **To run it again:** open the workflow → *Execute workflow* → within 2 minutes send the curl from step 5 to `…/webhook-test/fellwerk-enquiry-demo`.
