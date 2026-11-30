# n8n workflow documentation

**Files:** [`workflow.json`](workflow.json) (production: Google Sheets + Gmail) and [`workflow_demo.json`](workflow_demo.json) (runs anywhere with only an OpenAI credential; this is the one shown running below). Import in n8n via *⋯ → Import from URL / Import from File*.
**Use case:** Module 2, the **24/7 AI booking assistant**. A customer writes on WhatsApp, Instagram, email or the web form → the workflow reads the real free slots from the booking calendar → the AI understands the request, proposes up to 3 real slots and one fitting add-on, and drafts the reply → checks run → the draft lands in the front-desk queue. **Pilot rule: nothing is booked or sent automatically.**

```
New message (webhook) → Get free slots (calendar sheet) → Prepare message → Empty message? ─yes→ Fallback ──────────┐
                                                                               │no                                  │
                                                                               ▼                                    ▼
                                                        AI booking assistant (OpenAI) ─error→ Fallback ─→ Save draft to sheet → Needs a person? ─yes→ Alert salon manager (email)
                                                                               │ok                         ▲                         │                 └→ Reply to caller
                                                                               ▼                           │                         └no─────────────────→ Reply to caller
                                                                     Parse + safety checks ────────────────┘
```

## What each node does
| # | Node | Type | What it does |
|---|---|---|---|
| 1 | **New message (webhook)** | Webhook, POST `/fellwerk-enquiry` | Receives `{"message": "...", "channel": "whatsapp", "salon_id": "BER-PB"}`. In production the WhatsApp Business provider, Instagram, the web form and an email trigger post here. |
| 2 | **Get free slots** | Google Sheets, read tab `free_slots` (runs once) | Reads the free slots from the booking calendar (salon, date, start time, max dog size). Demo data: `data/synthetic/free_slots.csv`. In production: the booking tool's API. |
| 3 | **Prepare message** | Code | Trims the text, adds id and timestamp, flags empty messages, and builds the **system prompt**: rules + real price list + salon list + **today's live free slots**. The fixed part of the prompt is identical to `scripts/enquiry_assistant.py`, so the LangSmith test measures exactly this step. |
| 4 | **Empty message?** | IF | Empty text (sticker, voice note) skips the AI and goes to manual handling. |
| 5 | **AI booking assistant (OpenAI)** | HTTP Request → OpenAI `gpt-4o-mini`, JSON mode, temperature 0.2 | Returns category, breed, dog size, salon, language, **proposed_slots**, **upsell**, `needs_human` and the draft reply. Retries once; on error (key missing, OpenAI down, timeout) it uses the error output. |
| 6 | **Parse + safety checks** | Code | **Rule-based checks, not AI grading AI:** unknown category → "other"; any € amount not on the price list → flagged; **any proposed slot not in the calendar → flagged**; AI's own `needs_human` → flagged. Adds token counts for cost tracking. Status is always "DRAFT – staff must review". |
| 7 | **Fallback: manual handling** | Code | If the AI failed or the message was empty, the message is still saved, status "MANUAL – no AI draft". **No message is ever lost.** |
| 8 | **Save draft to sheet** | Google Sheets, append to tab `drafts` | One row per message: text, category, details, proposed slots, upsell, draft, flags, tokens. This is the front desk's queue: pick a slot, book it, send. |
| 9 | **Needs a person?** | IF | True for complaints, health/skin questions, matted coats, anxious dogs, invented prices or slots, AI errors. |
| 10 | **Alert salon manager (email)** | Gmail | Sends the message, why it was flagged and the (unsent) draft to the salon manager. |
| 11 | **Reply to caller** | Respond to Webhook | Returns category, status, proposed slots and draft as JSON (for testing and a future front-desk screen). |
| — | Sticky note | Note | Explains the flow inside n8n. |

## Set-up (≈ 10 minutes)
1. Import `workflow.json`.
2. Create credentials: **OpenAI** (API key), **Google Sheets** (OAuth), **Gmail** (OAuth); select them in nodes 2, 5, 8 and 10.
3. Make a Google Sheet with two tabs: `free_slots` (paste `data/synthetic/free_slots.csv`) and `drafts` (empty). Put its URL in nodes 2 and 8 (`REPLACE_WITH_YOUR_SHEET_ID`).
4. In node 10 change `salon-manager@example.com` to a real address.
5. Click *Test workflow* and send:
```bash
curl -X POST https://<your-n8n>/webhook-test/fellwerk-enquiry \
  -H "Content-Type: application/json" \
  -d '{"message":"Hallo, habt ihr diese Woche was frei in Kreuzberg? Golden Retriever, einmal komplett.","channel":"whatsapp"}'
```
Expected: category `booking_request`, salon `BER-KB`, 1–3 real Kreuzberg slots, upsell "De-shedding treatment", German draft with "ab 110 €". More test messages: `data/synthetic/enquiry_test_set.csv`.

## Why it is built this way
- **Human in the loop:** the workflow ends at a draft. There is no "book" or "send" node on purpose for the pilot. After the pilot, a "confirm simple bookings" branch can be added for unflagged messages from known customers.
- **Grounded:** prices and slots come from data, not from the model's imagination, and both are checked after the AI answers.
- **Transparent:** every row shows what the AI read, what it proposed, why it was flagged and how many tokens it used; the Python twin is traced in LangSmith.
- **Boring failures handled:** empty message, missing key, OpenAI down → the message still lands in the queue.
- **GDPR:** only the message text is sent to OpenAI (no phone number or name fields); retention: delete after 90 days.

## Tested: it runs (30 Nov 2026)
Imported into the Ironhack bootcamp n8n instance and run with the test message above.

![Green run in the bootcamp n8n](screenshots/01_bootcamp_n8n_run_green.png)

- **Which file:** [`workflow_demo.json`](workflow_demo.json), the same flow and the same Code nodes and prompt as `workflow.json`, but with no Google sign-in needed: the calendar node holds the demo free slots, and "Save draft" / "Alert salon manager" show their result in the run instead of writing to Google Sheets / Gmail. Only an **OpenAI credential** is needed. `workflow.json` is the production version with Google Sheets + Gmail.
- **Path taken:** webhook → Get free slots (100 slots) → Prepare message → Empty message? = false → AI booking assistant = success → Parse + safety checks → Save draft → Needs a person? = false → Reply to caller. Fallback and the manager alert correctly stayed unused.
- **Answer (HTTP 200)**, full record in [`test_run_2026-11-30.json`](test_run_2026-11-30.json): category `booking_request`, salon `BER-KB`, slots `BER-KB 2026-12-01 12:00; 2026-12-01 15:00; 2026-12-02 09:00` (all real), upsell de-shedding treatment, no safety flags, status "DRAFT - staff must review before sending", German draft reply.
- **To run it again:** open the workflow → *Execute workflow* → within 2 minutes send the curl from step 5 to `…/webhook-test/fellwerk-enquiry-demo`.
