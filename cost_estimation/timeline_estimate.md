# Timeline: prototype → pilot → rollout

Total ≈ 6 months from "yes" to all 10 salons. Dates assume a go decision in mid-January 2027.

| Phase | When | Duration | What happens | Exit criteria (go / no-go) |
|---|---|---|---|---|
| **0. Prepare** | Jan 2027 | 2 weeks | DPA with OpenAI (EU data region if available), short DPIA, WhatsApp Business API set-up, choose pilot salons, collect 200 real (anonymised) messages as test set | DPA signed, test set ready |
| **1. Prototype** | Feb 2027 | 2 weeks | Turn this Round 1 POC into the real flow: WhatsApp + email → n8n → OpenAI → draft in a shared inbox/sheet. LangSmith test on 200 messages | ≥ 85% correct category, 0 invented prices, draft in < 10 s |
| **2. Pilot** | Mar – Apr 2027 | 8 weeks | 2 salons (Prenzlauer Berg = busiest, Leipzig = smallest), ≈ 6 front-desk staff. Every draft reviewed by a person. Weekly spot check of 20 drafts, weekly 15-min feedback call | ≥ 80% of drafts sent with small or no edits; median first reply < 15 min in opening hours; ≥ 70% of pilot staff use it daily; no serious error (wrong price promised, health advice) |
| **3. Rollout** | May – Jun 2027 | 8 weeks | Remaining 8 salons in 3 waves (Berlin → Potsdam/Hamburg → Munich/Cologne); 2-h training per salon (AI Act Art. 4 literacy); dashboard tracks reply time and draft edits per salon | Same KPIs hold across all salons |
| **4. Next use case** | from Jul 2027 | ongoing | Start UC2 (reminders + rebooking), reuse the same n8n + LangSmith set-up | Lost-slot rate falls below 9% |

## Who is involved
- **Chleo (CEO):** go/no-go after each phase.
- **Ops lead (head office):** owner of the tool, weekly spot checks.
- **Freelancer:** build and maintenance (≈ 12 days build, ½ day/month after).
- **Pilot salon managers + front desk:** daily users, feedback.
- **Data protection officer (external):** DPA, DPIA, retention rules.

## Risks to the timeline
| Risk | Effect | Plan B |
|---|---|---|
| WhatsApp Business API approval takes long | Pilot starts late | Start the pilot with email + web form + Instagram only |
| Staff don't trust the drafts | Low usage in pilot | Show the LangSmith traces and the price check; let staff edit the prompt rules with us |
| Peak season (May–June) during rollout | Little time for training | Train in April for the first wave; keep rollout waves short |
