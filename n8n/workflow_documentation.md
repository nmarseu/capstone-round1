# n8n workflow documentation

**Files:** [`workflow.json`](workflow.json) (production: Google Sheets + Gmail nodes, for n8n with Google sign-in), [`workflow_appsscript.json`](workflow_appsscript.json) (the same production flow for n8n servers without Google sign-in, like the bootcamp server: Sheets and Gmail are reached through a small Google Apps Script, [`apps_script_sheet_api.gs`](apps_script_sheet_api.gs)) and [`workflow_demo.json`](workflow_demo.json) (same flow, runs with only an OpenAI credential). Both are built by [`scripts/build_n8n_workflow.py`](../scripts/build_n8n_workflow.py) from the same prompt and rules as [`scripts/enquiry_assistant.py`](../scripts/enquiry_assistant.py), so the LangSmith test measures what n8n runs.

**Round 2: one workflow for the whole AI operations layer.** The booking assistant (M2) now also does part of the staffing (M3) and waitlist (M1) jobs:
- **M2 booking assistant:** a message comes in on WhatsApp, Instagram, email or the web form → the AI understands it, proposes up to 3 **real** free slots and one fitting add-on, and drafts the reply → rule checks → the draft lands in the front-desk queue.
- **M3 staffing:** the salon's free slots are ranked by how busy that weekday is (from 12 months of bookings). A **flexible customer** ("egal welcher Tag", "any day next week") gets **Tue/Wed first, Saturday last**, so Saturday stays for people who can only come then. Every requested weekday is saved in the `drafts` tab as a demand signal for the staffing forecast.
- **M1 waitlist:** "cancel tomorrow's 9am" **frees that slot** and drafts an offer for the first matching person on the waitlist (same salon, fitting day, oldest first), saved in the `waitlist_offers` tab.
- **Vet rule:** a vet is mentioned only for skin, wounds or illness. Matted, anxious and first-time dogs are groomer work.
- **M3 weekly staffing plan (second trigger, every Monday 7:00):** reads the last 8 weeks of bookings per salon and weekday (`recent_demand` tab), keeps each salon's paid groomer hours, moves them to the days customers book (e.g. *5 h Wed → Sat*), flags salons that need a floater groomer, saves the plan to the `staffing_plan` tab and emails it to the managers. Same rule as [`scripts/staffing_plan.py`](../scripts/staffing_plan.py) (checked: identical output for all 50 salon-days). Suggestion only: managers build the rota.

**Pilot rule: nothing is booked, cancelled or sent automatically.** Code does the deterministic parts (find the salon, rank slots, checks, waitlist match); the AI only understands the message and writes the draft.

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
| 5 | **Prepare message** | Code | Finds the salon (customer record or words like "Kreuzberg", "Köln"), keeps **only that salon's slots** ranked **quietest day first** with a "quiet/busy day" tag, and builds the system prompt (rules + price list + salons + these slots). |
| 6 | **Empty message?** | IF | Empty text (sticker, voice note) skips the AI and goes to manual handling. |
| 7 | **AI booking assistant (OpenAI)** | HTTP Request → `gpt-4o-mini`, JSON mode, temperature 0.2 | Returns category, breed, size, dog name, salon, language, **requested_day** (weekday or "flexible"), **proposed_slots**, **cancelled_date/time**, upsell, `needs_human` and the draft. Retries once; on error it uses the error output. |
| 8 | **Parse + checks + staffing + waitlist** | Code | **Rule checks, not AI grading AI:** unknown category; € amount not on the price list; slot not in the calendar; draft says booked/confirmed/cancelled; draft says "no slots" although the salon has some; vet mentioned without a health reason. **M3:** a flexible customer's slots are re-ordered quietest day first. **M1:** a cancellation with a time becomes a freed slot, matched to the waitlist, with a drafted offer. |
| 9 | **Fallback: manual handling** | Code | AI failed or message empty: the message is still saved, status "MANUAL – no AI draft". **No message is ever lost.** |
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
| 21 | **Email staffing plan** | Gmail (once) | One email with the moves for all 10 salons. |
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
2. In n8n: import `workflow_appsscript.json`, paste the URL into **Settings**, pick the OpenAI credential, save, activate.
The script can only read the three input tabs, append to `drafts` / `waitlist_offers`, and send the alert to the sheet owner's Gmail; customer text is never written as a formula.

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

**Weekly staffing branch (M3), same day.** Started with *Execute workflow → Every Monday 7:00*. It read 50 rows from `recent_demand` (8 weeks of bookings) and wrote **50 rows to the `staffing_plan` tab** for the week of 2026-12-07, identical to `scripts/staffing_plan.py`. Examples: Prenzlauer Berg *5 h Wed → Sat; 2 h Thu → Fri; 1 h Tue → Fri*, floater +16 h/week; Munich *5 h Wed → Fri*, Friday busy 115% → 87%. One email with the plan went to the manager.
*What went wrong first:* the append node sent all 50 rows at once and Apps Script kept only 12. Fix: the append nodes now send one row at a time (*Batching: 1 item, 300 ms*); the second run wrote all 50.

Screenshots: [`screenshots/02_production_run_green.png`](screenshots/02_production_run_green.png) (n8n run) and [`screenshots/03_gmail_alert.png`](screenshots/03_gmail_alert.png) (Gmail alert). The rows the run wrote to the Google Sheet are copied in the run record.

## Round 1: the demo version ran (30 Nov 2026)
Imported into the Ironhack bootcamp n8n instance and run with the test message above.

![Green run in the bootcamp n8n](screenshots/01_bootcamp_n8n_run_green.png)

- **Which file:** [`workflow_demo.json`](workflow_demo.json), the same flow and the same Code nodes and prompt as `workflow.json`, but with no Google sign-in needed: the calendar node holds the demo free slots, and "Save draft" / "Alert salon manager" show their result in the run instead of writing to Google Sheets / Gmail. Only an **OpenAI credential** is needed. `workflow.json` is the production version with Google Sheets + Gmail.
- **Path taken:** webhook → Get free slots (100 slots) → Prepare message → Empty message? = false → AI booking assistant = success → Parse + safety checks → Save draft → Needs a person? = false → Reply to caller. Fallback and the manager alert correctly stayed unused.
- **Answer (HTTP 200)**, full record in [`test_run_2026-11-30.json`](test_run_2026-11-30.json): category `booking_request`, salon `BER-KB`, slots `BER-KB 2026-12-01 12:00; 2026-12-01 15:00; 2026-12-02 09:00` (all real), upsell de-shedding treatment, no safety flags, status "DRAFT - staff must review before sending", German draft reply.
- **To run it again:** open the workflow → *Execute workflow* → within 2 minutes send the curl from step 5 to `…/webhook-test/fellwerk-enquiry-demo`.
