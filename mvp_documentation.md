# MVP documentation: install and run

The MVP is **one n8n workflow** for the whole Fellwerk AI operations layer, with a Google Sheet as calendar and database, Gmail for manager alerts, a booking landing page and a LangSmith test. It grew out of the Round 1 POC ([`poc_documentation.md`](poc_documentation.md)); the use case is in [`use_case_definition.md`](use_case_definition.md).

**Pilot rule built in:** nothing is sent or published automatically. Every AI result is a **draft** or a **suggestion** in the sheet for a person to act on. The one automatic step is code, not AI: a slot the customer picks themselves on the booking page goes straight into the `bookings` schedule with a groomer (and back into `free_slots` on cancellation); the confirmation message is still a draft.

**Demo recording (MVP, 2–5 min):** [Fellwerk.mov on Google Drive](https://drive.google.com/file/d/1U2npHeOqZjg_N6twNL_velkv19mAIy0v/view).

## 1. What it does
| Trigger | Module | Result |
|---|---|---|
| **New message (webhook)**: WhatsApp / Instagram / email / landing page | **M2** booking assistant | Category, dog, salon, up to 3 **real** free slots, one fitting add-on and a draft reply in German or English → `drafts` tab. Rule checks on every price and slot; anything flagged → Gmail alert to the manager |
| same | **M3** quiet days | A flexible customer ("egal welcher Tag") gets Tue/Wed first, Saturday last; the requested weekday is logged as a demand signal |
| same | **M1** waitlist | "Cancel tomorrow's 9am" frees the slot and drafts an offer for the first matching waitlist customer → `waitlist_offers` tab |
| same | **Schedule** | A slot picked on the landing page is **booked at once**: groomer from this week's rota (works that day, free at that time, large-dog skill for size L, fewest dogs first) → row in `bookings`, slot **deleted from `free_slots`** (gone from the booking page). A cancellation sets the booking to CANCELLED and puts the slot back |
| same | Error paths | Empty or one-word message, calendar unreachable, OpenAI failure, booking request without salon or dog → `error_log` tab; the message is never lost |
| **Every Monday 7:00** | **M3** staffing | Last 8 weeks of bookings → same paid hours moved to the busy days → `staffing_plan` tab; **rota by name** from the `employees` tab → `rota` tab; plan + rota emailed to managers |
| **Every day 8:00** | **M1** rebooking reminders | Dogs whose last visit was 4 weeks ago, with consent and no next booking → reminder draft with two fitting slots → `reminders` tab |
| **Load existing bookings (once)** | Set-up | Copies the 746 synthetic appointments of 1–5 Dec (`data/synthetic/bookings.csv`) into `bookings`, so the schedule looks like a real salon. Every slot still in `free_slots` is a gap in one groomer's day |

```
Landing page / WhatsApp / email ──POST──► n8n webhook ─► read free_slots, weekday_load, waitlist ─► Prepare (salon, slots quietest first)
                                                         ├─ input problem ─► Fallback ─► drafts + error_log + alert
                                                         └─ OpenAI gpt-4o-mini (JSON) ─► Parse + rule checks + M3 + M1 ─► drafts
                                                                                                     ├─ picked slot ─► book: groomer from rota ─► bookings, slot removed from free_slots
                                                                                                     ├─ freed slot ─► waitlist_offers + booking CANCELLED, slot back in free_slots
                                                                                                     ├─ missing info ─► error_log
                                                                                                     └─ needs a person ─► Gmail alert
Every Monday 7:00 ─► recent_demand + employees ─► staffing plan + rota ─► staffing_plan, rota + email
Every day 8:00    ─► dogs (last visit = today − 28 d) + free_slots ─► reminder drafts ─► reminders
Load existing bookings (once) ─► data/synthetic/bookings.csv ─► bookings
```
Node-by-node description: [`n8n/workflow_documentation.md`](n8n/workflow_documentation.md).

## 2. Files
| File | What |
|---|---|
| [`n8n/workflow_appsscript.json`](n8n/workflow_appsscript.json) | **The MVP** for n8n servers without Google sign-in (like the bootcamp server): Sheets and Gmail through an Apps Script web app. 50 nodes |
| [`n8n/workflow.json`](n8n/workflow.json) | Same flow with native Google Sheets + Gmail nodes (for n8n with Google sign-in) |
| [`n8n/workflow_demo.json`](n8n/workflow_demo.json) | Same flow, needs only an OpenAI key (built-in demo slots, nothing written) |
| [`n8n/apps_script_sheet_api.gs`](n8n/apps_script_sheet_api.gs) | The Apps Script bridge: read input tabs, append to output tabs, book / cancel a slot (with a lock), send the alert |
| [`n8n/code/`](n8n/code/) | Code-node JavaScript for reminders, rota, the error-log row and the groomer choice (`assign_groomer.js`, the same function is in the Apps Script) |
| [`docs/index.html`](docs/index.html), [`docs/data.json`](docs/data.json) | Booking landing page (GitHub Pages) |
| [`scripts/build_n8n_workflow.py`](scripts/build_n8n_workflow.py) | Generates all three workflow files from the same prompt and rules as the Python assistant |
| `data/synthetic/*.csv` | Input data for the sheet tabs (all synthetic) |
| [`langsmith/`](langsmith/README.md) | 30-message test with 11 rule-based checks |

## 3. Prerequisites
- An **n8n** instance (we used the Ironhack bootcamp n8n; n8n Cloud or self-hosted also work).
- An **OpenAI API key** (model `gpt-4o-mini`).
- A **Google account** for the Sheet, Apps Script and Gmail.
- For the Python twins and the LangSmith test: Python 3.11+, `pip install -r requirements.txt`, and a `.env` with `OPENAI_API_KEY` and `LANGSMITH_API_KEY` (copy `.env.example`; never commit `.env`).

## 4. Install (≈ 20 minutes)
### 4.1 Google Sheet
Create a Google Sheet with these 13 tabs (names exactly as written).

**Input tabs:** paste the CSV of the same name from `data/synthetic/` (header row included).
| Tab | Source |
|---|---|
| `free_slots` | `free_slots.csv` (calendar; in production a nightly export or the booking tool's API) |
| `weekday_load` | `weekday_load.csv` (% booked per salon and weekday) |
| `waitlist` | `waitlist.csv` |
| `recent_demand` | `recent_demand.csv` (last 8 weeks of booked hours) |
| `dogs` | `dogs.csv`, or in cell A1: `=IMPORTDATA("https://raw.githubusercontent.com/nmarseu/capstone-round1/<branch>/data/synthetic/dogs.csv")` → click *Allow access*, then format columns J, K, R as `yyyy-mm-dd` (the reminder filter compares dates as text) |
| `employees` | `employees.csv` (38 fictional groomers) |

**Output tabs:** only the header row; n8n fills them.
| Tab | Header row |
|---|---|
| `drafts` | message_id, received_at, channel, message, category, breed, dog_size, dog_name, salon_id, language, requested_day, proposed_slots, upsell, draft_reply, freed_slot, waitlist_status, waitlist_id, waitlist_customer, waitlist_dog, waitlist_offer_draft, needs_human, check_notes, status, model, tokens_in, tokens_out, contact, missing_info, error_type |
| `waitlist_offers` | created_at, from_message_id, freed_slot, waitlist_id, customer, dog, offer_draft, status |
| `staffing_plan` | salon_id, weekday, booked_hours, current_hours, suggested_hours, change_hours, busy_now_pct, busy_after_pct, weekly_paid_hours, weekly_booked_hours, moves, floater_needed_hours, data_label |
| `rota` | salon_id, employee_id, name, role, skills, Tue, Wed, Thu, Fri, Sat, planned_hours, contract_hours, data_label |
| `reminders` | created_on, dog_id, dog_name, owner_first_name, salon_id, last_visit, channel, language, offered_slots, reminder_draft, status |
| `error_log` | logged_at, message_id, channel, error_type, details, message, contact, what_happens |
| `bookings` | the schedule; created by the Apps Script on the first run of **Load existing bookings (once)** (columns as in `data/synthetic/bookings.csv`). Sort or filter by `salon_id`, `date`, `start` (*Data → Create a filter view* per salon) |

### 4.2 Apps Script bridge
1. In the sheet: *Extensions → Apps Script*, delete the default code, paste [`n8n/apps_script_sheet_api.gs`](n8n/apps_script_sheet_api.gs), *Save*.
2. *Deploy → New deployment → Web app*. Execute as **Me**, access **Anyone**. *Deploy*, authorise (*Advanced → Go to project* if Google warns).
3. Copy the **web app URL**. Treat it like a password: don't put it in a public repo.
4. After any code change: *Deploy → Manage deployments → edit → New version* (the URL stays the same).

### 4.3 n8n
1. *Workflows → Import from file* → `n8n/workflow_appsscript.json`.
2. Paste the web app URL into the four nodes **Settings**, **Settings (weekly)**, **Settings (daily)** and **Settings (set-up)**.
   *Shortcut:* `FELLWERK_SHEET_API_URL=<url> FELLWERK_OUT=<file> python scripts/build_n8n_workflow.py` writes an import file with the URL already in it (keep that file private).
3. Open **AI booking assistant (OpenAI)** and pick or create the OpenAI credential.
4. *Save.*

### 4.4 Landing page
- Live: `https://nmarseu.github.io/capstone-round1/?hook=<your n8n webhook URL>` (GitHub Pages: *Settings → Pages → Deploy from branch*, folder `/docs`). The hook is remembered in the browser, so it is needed only once.
- Optional `&api=<Apps Script URL>` loads live free slots from the sheet instead of `docs/data.json`.
- Local: open `docs/index.html` in a browser; rebuild its data with `python scripts/build_landing_page.py`.

## 5. Run
**Important:** clicking ▷ on a trigger node runs **only that node**. Use the **Execute workflow** button at the bottom and pick the trigger. On the bootcamp server production webhooks return a server error, so use **test mode** (one message per *Execute workflow*).

### 5.1 Booking messages
1. *Execute workflow* → pick **New message (webhook)**. n8n now waits ≈ 2 minutes.
2. Send a message, either from the landing page or with curl:
```bash
curl -X POST https://<your-n8n>/webhook-test/fellwerk-enquiry-gs \
  -H "Content-Type: application/json" \
  -d '{"message":"Guten Morgen, Bella (Shih Tzu) braucht einen Schnitt, gerne Potsdam, egal welcher Tag nächste Woche.","channel":"whatsapp"}'
```
| Test message | What to expect |
|---|---|
| Bella, Potsdam, "egal welcher Tag" | `booking_request`, POT-01, requested day `flexible`, first slots on Wed/Tue, row in `drafts` |
| `{"message":"Hi! Need to cancel tomorrow's 9am for Coco, sorry","channel":"whatsapp","salon_id":"BER-PB"}` | freed slot `BER-PB 2026-12-01 09:00`, row in `waitlist_offers` |
| "rote Stellen am Bauch und kratzt sich viel" | flagged for a person, vet suggested, **Gmail alert** |
| `{"message":"hi","channel":"whatsapp"}` | no AI call, status "MANUAL", row in `error_log` (`input_problem`) |
| Landing page booking with a picked slot | slot booked: new row in `bookings` with the groomer's name, the slot is gone from `free_slots` and from the landing page; the draft is the booking confirmation ("you're booked … See you then!"), status "CONFIRMATION DRAFT – slot booked (bookings tab), front desk sends this" |
| Landing page booking while OpenAI is down | still booked from the form (no AI needed), confirmation draft, `error_log` row `ai_failed` so the key gets fixed |
| Same slot picked again (two customers at once) | no second booking; `error_log` row `slot_taken` ("front desk offers another time") |
| Cancellation of a booked slot, e.g. `{"message":"Please cancel Friday 4 Dec 15:00 for <dog>","channel":"whatsapp","salon_id":"BER-PB"}` | booking status "CANCELLED – slot back in free_slots", the slot is free again, waitlist offer drafted |

More messages: `data/synthetic/enquiry_test_set.csv`.

### 5.2 Existing appointments (once, before the first booking)
*Execute workflow* → pick **Load existing bookings (once)**. Result: tab `bookings` with 746 rows (all salons, 1–5 Dec). Run it once: a second run is refused, so real bookings are never overwritten. Rebuild the file with `python scripts/build_bookings.py`.

### 5.3 Weekly staffing plan and rota
*Execute workflow* → pick **Every Monday 7:00**. Result: 50 rows in `staffing_plan` (10 salons × 5 days), 41 rows in `rota` (38 groomers + open shifts), one email with the plan.

### 5.4 Daily rebooking reminders
*Execute workflow* → pick **Every day 8:00**. Result: one row per dog due today in `reminders` (36 on 1 Dec 2026), status "DRAFT – front desk sends".

To run on schedule, *activate* the workflow (on a server where production triggers work).

## 6. Results of the MVP runs (1 Dec 2026, bootcamp n8n, real Google Sheet)
| Run | Result |
|---|---|
| Booking messages | Correct category, salon and real slots; flexible customer got Potsdam's quietest days; cancellation produced a waitlist offer; skin problem raised a Gmail alert. ≈ 14 s per message, ≈ 1,400–1,700 input tokens |
| Error path | "hi" → `input_problem` row in `error_log`, no AI call |
| Weekly branch | 50 `staffing_plan` rows and 41 `rota` rows, **identical** to `scripts/staffing_plan.py` (e.g. Prenzlauer Berg 5 h Wed → Sat) |
| Daily branch | 36 reminder drafts, **identical** to `scripts/rebooking_reminders.py 2026-12-01` |
| LangSmith (Python twin, 30 messages) | Category **93%**, invented prices/slots **0**, vet rule 100%, quiet-day-first 100%, ≈ $0.0003 per message ([details](langsmith/README.md#round-2-results)) |

| Schedule (3 Dec) | **Load existing bookings (once)** wrote 746 appointments to `bookings`; a landing-page booking (BER-PB, Sat 5 Dec 16:30, size S) got groomer Ali Braun from the rota and its slot left `free_slots` |

Run record: [`n8n/test_run_2026-12-01_production.json`](n8n/test_run_2026-12-01_production.json).

## 7. Check the logic without n8n (Python twins)
Every rule in the workflow has a Python twin, so the logic can be tested and traced:
```bash
python scripts/staffing_plan.py                    # writes data/synthetic/staffing_plan.csv and rota.csv
python scripts/rebooking_reminders.py 2026-12-01   # writes data/synthetic/reminders_2026-12-01.csv
python scripts/enquiry_assistant.py                # one booking-assistant call
python langsmith/run_langsmith_eval.py             # 30-message test, traced in LangSmith
python scripts/build_n8n_workflow.py               # rebuild the three workflow files after a rule change
```

## 8. Troubleshooting
| Problem | Fix |
|---|---|
| Only the trigger node turns green | You clicked ▷ on the node. Use *Execute workflow* and pick the trigger |
| Webhook returns 404 | The workflow isn't listening: click *Execute workflow* first, then send within 2 minutes; use `/webhook-test/` |
| Production webhook returns 500 (bootcamp server) | Use test mode |
| Rows missing in an output tab | Re-deploy the latest Apps Script (*New version*); it writes many rows in one locked call (`append_rows`) |
| `dogs` tab shows `#REF!` | Click *Allow access* on the IMPORTDATA cell |
| No reminders | Date columns in `dogs` must be formatted `yyyy-mm-dd`; check that a dog's `last_visit` is exactly 28 days before the run date |
| Draft says "MANUAL – no AI draft" | OpenAI key or quota; see the `error_log` row |
| Landing page says "not sent" | Open it once with `?hook=<webhook URL>` and start *Execute workflow* first |
| `bookings` tab not created / "unknown action" | The Apps Script is an old version: paste the latest file and deploy a *New version* |
| Groomer is "open - manager assigns" | Nobody on the rota works that day and is free at that time: run the Monday branch (fills `rota`) or assign by hand |

## 9. Limits of the MVP
- Synthetic data only; the calendar is a sheet, not the booking tool.
- The Apps Script URL and the webhook are open to anyone who has the URL. Production needs authenticated access (see [`gdpr_documentation.md`](gdpr_documentation.md#8-security-art-32)).
- Test mode handles one message per run on the bootcamp server.
- The schedule is a sheet tab: a website booking takes the slot at once, other channels are booked by the front desk; real calendar sync comes with the booking tool's API.
- Replies are drafts; WhatsApp Business API and sending come in the pilot.
- The landing page already shows the AI disclosure line (AI Act Art. 50) and an un-ticked consent box; the WhatsApp greeting and email footer get the same line in the pilot.
