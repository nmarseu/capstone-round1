# n8n workflow documentation

**File:** [`workflow.json`](workflow.json) — import in n8n via *Workflows → Import from File*.
**Use case:** UC1, enquiry triage + reply drafts. A customer message comes in, the AI sorts it and drafts a reply, a person reviews and sends it. **Nothing is sent to a customer automatically.**

```
New message (webhook) → Prepare message → Empty message? ─yes→ Fallback ─┐
                                              │no                       │
                                              ▼                         ▼
                         AI: sort + draft reply (OpenAI) ─error→ Fallback ─→ Save draft to sheet → Needs a person? ─yes→ Alert salon manager (email)
                                              │ok                        ▲                          │                └──→ Reply to caller
                                              ▼                          │                          └no──────────────────→ Reply to caller
                                   Parse + safety checks ────────────────┘
```

## What each node does
| # | Node | Type | What it does |
|---|---|---|---|
| 1 | **New message (webhook)** | Webhook (POST `/fellwerk-enquiry`) | Receives a message as JSON: `{"message": "...", "channel": "whatsapp", "salon_id": "BER-PB"}`. In production the WhatsApp provider, the web form and an email trigger post here. |
| 2 | **Prepare message** | Code | Trims the text, adds an id and timestamp, flags empty messages, and attaches the **system prompt** (rules + real price list + salon list). The prompt is identical to `scripts/enquiry_assistant.py`, so the LangSmith test measures exactly this step. |
| 3 | **Empty message?** | IF | Empty text (e.g. a sticker or voice note) skips the AI and goes to manual handling. |
| 4 | **AI: sort + draft reply (OpenAI)** | HTTP Request → OpenAI `gpt-4o-mini`, JSON mode, temperature 0.2 | Returns category, breed, dog size, salon, language, `needs_human`, and a draft reply in the customer's language. Retries once; on error (key missing, OpenAI down, timeout) it uses the error output. |
| 5 | **Parse + safety checks** | Code | Parses the JSON. **Rule-based checks, not AI grading AI:** unknown category → "other"; any € amount in the draft that is not on the price list → flagged; AI's own `needs_human` → flagged. Adds token counts for cost tracking. Status is always "DRAFT – staff must review". |
| 6 | **Fallback: manual handling** | Code | If the AI step failed or the message was empty, the message is still saved with status "MANUAL – no AI draft". **No message is ever lost.** |
| 7 | **Save draft to sheet** | Google Sheets (append to tab `drafts`) | One row per message: message, category, extracted details, draft, flags, tokens. This is the front desk's review queue for the POC (later: shared inbox). |
| 8 | **Needs a person?** | IF | True for complaints, health/skin questions, matted coats, anxious dogs, invented prices or AI errors. |
| 9 | **Alert salon manager (email)** | Gmail | Sends the message, the reason it was flagged, and the (unsent) draft to the salon manager. |
| 10 | **Reply to caller** | Respond to Webhook | Returns the category, status and draft as JSON (handy for testing and for a future front-desk UI). |
| — | Sticky note | Note | Explains the flow inside n8n. |

## Set-up (≈ 10 minutes)
1. Import `workflow.json`.
2. Create credentials: **OpenAI** (API key), **Google Sheets** (OAuth), **Gmail** (OAuth). Select them in nodes 4, 7 and 9.
3. In node 7 replace `REPLACE_WITH_YOUR_SHEET_ID` with a Google Sheet that has a tab named `drafts` (headers are created automatically).
4. In node 9 change `salon-manager@example.com` to a real address.
5. Click *Test workflow*, then send a test message:
```bash
curl -X POST https://<your-n8n>/webhook-test/fellwerk-enquiry \
  -H "Content-Type: application/json" \
  -d '{"message":"Hallo, was kostet ein Schnitt für meinen Cockapoo in Kreuzberg?","channel":"whatsapp"}'
```
Test messages: `data/synthetic/enquiry_test_set.csv` (25 labelled examples).

## Why it is built this way
- **Human in the loop:** the workflow ends at a *draft*; there is no "send to customer" node on purpose.
- **Transparent:** every row in the sheet shows what the AI read, what it answered, why it was flagged and how many tokens it used. Every call is also traceable in LangSmith via the Python version.
- **Boring failures handled:** empty message, missing key, OpenAI down → message still lands in the queue.
- **GDPR:** only the message text is sent to OpenAI (no phone number or name fields); the sheet is the only storage; retention rule: delete after 90 days.
