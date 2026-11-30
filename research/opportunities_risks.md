# Opportunities and risks

Where AI can help Fellwerk, and where it could hurt. Each opportunity is paired with the main risk it brings and how we contain it. The rule behind all of it: **AI does the admin, a person makes every decision about customers and dogs.**

## Opportunity and risk map

| # | Opportunity | Evidence (see `sector_research.md`) | Risk | How we contain it |
|---|---|---|---|---|
| 1 | **Answer routine messages in minutes**, also at night and on Sunday | 82% of ≈ 49,000 messages are routine; median reply ≈ 1.7 h; 22% arrive after hours | AI **invents a price, a free slot or a service** | Price list is given to the AI; rule "never confirm a booking"; automatic check that every € amount is on the list (LangSmith evaluator); staff send every reply |
| 2 | **Give groomers their hours back** (less phone, more dogs) | ≈ 4,100 staff hours/year on messages; groomers are scarce | Staff stop reading drafts and click "send" blindly | Draft is never sent automatically; weekly spot check of 20 replies; Art. 4 AI Act literacy training |
| 3 | **Fewer empty slots** through timely reminders and rebooking nudges | 12.3% of slots lost, ≈ €253k/year; 9.3% lost with reminder vs 14.6% without | Too many messages feel like spam; messages sent without consent | Max. 2 reminders per booking; WhatsApp/SMS only with opt-in (UWG §7, GDPR); easy opt-out |
| 4 | **Convert more enquiries** by replying while the customer still cares | 42% booking rate when answered < 1 h vs 25%; 71% of salon regulars skipped booking when hard to reach (Zenoti) | Customers feel tricked if they don't know it's AI | Reply is sent by a person; if a chatbot ever answers directly, it says it is an AI (AI Act Art. 50) |
| 5 | **Consistent tone and information across 10 salons and 2 languages** | 19% of messages in English (Berlin expats); 10 salons answer differently today | Wrong salon, wrong opening hours, wrong breed advice | Salon list in the prompt; AI asks when the salon is unclear; breed/coat advice limited to "what we offer" |
| 6 | **Better owner updates** after each groom (report card) | Owners ask "how was my dog?"; groomers write nothing today (estimate) | AI sounds like a **vet diagnosis** ("your dog has dermatitis") | Prompt forbids medical terms; health notes become "we noticed red skin, please ask your vet"; groomer approves |
| 7 | **Data for management** (which salon loses most slots, which questions repeat) | Today nobody counts messages | Using message data to **score individual staff** | Dashboard shows salon level only; no employee ranking (works council / Betriebsrat sensitive) |

## Cross-cutting risks

| Area | Risk | Mitigation |
|---|---|---|
| **GDPR** | Customer messages contain names, phone numbers, sometimes addresses; they go to an AI provider | DPA with the provider, EU data region where available, send only the message text (no phone number), delete raw messages after 90 days, short DPIA before the pilot |
| **Regulatory (AI Act)** | Is this high-risk? | No: no decisions about people's access to services, credit or jobs. Minimal risk + transparency + Art. 4 AI literacy. We write "prepared", not "fully compliant" |
| **Technical** | OpenAI is down, key missing, empty message | Fallback: message goes to the normal inbox unchanged; error branch in n8n; friendly error in the script |
| **Business** | AI cost grows with volume | ≈ €0.0003 per message with a small model (see `cost_analysis.md`); monthly budget alert |
| **People** | Groomers fear being replaced | Message: "AI takes the phone, not the scissors". Groomers keep every customer decision |

## What we avoid on purpose
- **No automatic booking or cancelling** by the AI. A wrong booking means a dog and a groomer at the wrong place.
- **No dynamic or individual pricing** by AI (unfair, hurts trust).
- **No health advice** about dogs. That is the vet's job.
- **No staff performance scoring** from message data.
