# Timeline: prototype → pilot → rollout

≈ 9 months from "yes" to all three modules in all 10 salons. Dates assume a go decision in mid-January 2027. Modules go in the order M2 → M1 → M3, because each one builds on the previous one's channel and data.

| Phase | When | Duration | What happens | Exit criteria (go / no-go) |
|---|---|---|---|---|
| **0. Prepare** | Jan 2027 | 2 weeks | [Salon-owner calls](../research/salon_owner_calls.md) (booking tool + slot export, real no-show and weekday numbers); DPA with OpenAI (EU region if available), short DPIA, WhatsApp Business API, connect the booking calendar, collect 200 anonymised real messages as test set | DPA signed, calendar readable, test set ready |
| **1. Prototype M2** | Feb 2027 | 2 weeks | Turn the Round 1 POC into the real flow on WhatsApp + web + email; LangSmith test on 200 messages | ≥ 85% correct category, **0 invented prices or slots**, answer in < 10 s |
| **2. Pilot M2** | Mar – Apr 2027 | 8 weeks | 2 salons (Prenzlauer Berg = busiest, Leipzig = smallest). AI proposes, front desk confirms every booking. Weekly spot check of 20 conversations | ≥ 80% of drafts sent with small or no edits; median reply < 5 min (24/7); ≥ 70% of staff use it daily; no serious error |
| **3. Build + pilot M1** | Apr – Jun 2027 | 10 weeks | Retrain no-show model on real bookings; smart reminders, waitlist offers and win-back in the 2 pilot salons | Lost slots < 9% in pilot salons; complaint rate about messages < 1% |
| **4. Rollout M2 + M1** | Jun – Jul 2027 | 8 weeks | Remaining 8 salons in 3 waves (Berlin → Potsdam/Hamburg → Munich/Cologne/Leipzig); 3-h training per salon incl. AI Act Art. 4 literacy. Optional: auto-confirm simple bookings if pilot KPIs held | Same KPIs hold in every salon |
| **5. M3 Smart staffing** | Aug – Sep 2027 | 8 weeks | Forecast + shift suggestions, first as a shadow plan next to the managers' own rota, then used for real in 3 salons | Overbooked days < 10%, under-70% days < 15% in those salons; managers find suggestions useful |
| **6. Run** | from Oct 2027 | ongoing | Monthly KPI review with Chleo on the dashboard; retrain model quarterly | — |

## Who is involved
- **Chleo (CEO):** go/no-go after each phase.
- **Ops lead (head office):** owner of the AI layer, weekly spot checks.
- **Freelancer:** build (≈ 35 days) and maintenance (1 day/month).
- **Salon managers + front desk:** daily users; managers own rotas.
- **Groomers + works council:** consulted before M3.
- **Data protection officer (external):** DPA, DPIA, retention rules.

## Risks to the timeline
| Risk | Effect | Plan B |
|---|---|---|
| WhatsApp Business API approval is slow | M2 pilot starts late | Start with web form + email + Instagram |
| Booking tool has no usable API | No live slots | Nightly export of free slots to a sheet (as in the POC). **Checked early:** questions 1–2 of the [salon-owner calls](../research/salon_owner_calls.md) ask which booking tool owners use and whether it can export free slots |
| Staff don't trust the drafts | Low usage | Show LangSmith traces and the checks; let staff shape the prompt rules |
| Peak season (May–June) | Little time for training | Train wave 1 in April; keep waves short |
