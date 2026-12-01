"""M3 Smart staffing: a weekly shift suggestion per salon, based on our own bookings.

    python scripts/staffing_plan.py

Input : data/synthetic/appointments.csv (bookings), data/synthetic/salons.csv (groomer FTE, grooming tables)
Output: data/synthetic/recent_demand.csv  booked groomer hours per salon and weekday, last 8 weeks
                                          (this is also the 'recent_demand' tab the n8n workflow reads)
        data/synthetic/staffing_plan.csv  suggested groomer hours per salon and weekday + the moves

The rule (simple and explainable, the same in the n8n Code node "Staffing plan (M3)"):
1. Demand = average booked grooming hours on that weekday over the last 8 weeks.
2. Keep each salon's paid groomer hours per week the same (FTE x 7.5 h x 5 days).
3. Spread those hours over the week in proportion to demand, as whole-hour changes, with at least
   7.5 h (one groomer) and at most tables x 10 h on any day (a long day with staggered shifts,
   e.g. Saturday 8:00-19:00). Changes under 1 hour are ignored.
4. Report the moves ("move 6 h from Tue to Sat") and the busy % before and after.
5. If demand needs more than the paid hours at 85% busy, flag a floater groomer.
Managers build the final rota; this is a suggestion, not an automatic change.
"""
from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SYN = ROOT / "data" / "synthetic"
DAYS = ["Tue", "Wed", "Thu", "Fri", "Sat"]
HOURS_PER_FTE_DAY = 7.5
TARGET_BUSY = 0.85
MAX_HOURS_PER_TABLE_DAY = 10  # long day with staggered shifts (ESTIMATE)
WEEKS = 8


def recent_demand() -> pd.DataFrame:
    a = pd.read_csv(SYN / "appointments.csv", parse_dates=["appointment_date"])
    salons = pd.read_csv(SYN / "salons.csv")
    end = a.appointment_date.max()
    recent = a[a.appointment_date > end - pd.Timedelta(weeks=WEEKS)]
    per_day = recent.groupby(["salon_id", "appointment_date"]).duration_min.sum().reset_index()
    per_day["weekday"] = per_day.appointment_date.dt.strftime("%a")
    d = (per_day.groupby(["salon_id", "weekday"]).duration_min.sum() / 60 / WEEKS).round(1)
    d = d.rename("booked_hours").reset_index().merge(salons[["salon_id", "groomers_fte", "grooming_tables"]])
    d["weeks"] = f"{(end - pd.Timedelta(weeks=WEEKS) + pd.Timedelta(days=1)).date()} to {end.date()}"
    d["weekday"] = pd.Categorical(d.weekday, DAYS, ordered=True)
    return d.sort_values(["salon_id", "weekday"]).reset_index(drop=True)


def R(x: float) -> int:
    """Round like JavaScript Math.round, so Python and the n8n Code node give the same plan."""
    return math.floor(x + 0.5)


def plan_salon(rows: pd.DataFrame) -> tuple[list[dict], dict]:
    fte, tables = float(rows.groomers_fte.iloc[0]), int(rows.grooming_tables.iloc[0])
    now = fte * HOURS_PER_FTE_DAY
    weekly = now * len(DAYS)
    demand = {r.weekday: float(r.booked_hours) for r in rows.itertuples()}
    lo, hi = HOURS_PER_FTE_DAY, tables * MAX_HOURS_PER_TABLE_DAY
    # proportional split with min/max per day, then whole hours that still add up to the weekly total
    fixed: dict[str, float] = {}
    while True:
        free = [d for d in DAYS if d not in fixed]
        left = weekly - sum(fixed.values())
        tot = sum(demand[d] for d in free) or 1
        share = {d: left * demand[d] / tot for d in free}
        clip = {d: min(max(v, lo), hi) for d, v in share.items() if v < lo or v > hi}
        if not clip:
            break
        fixed.update(clip)
    share = {**fixed, **share}
    change = {d: math.floor(share[d] - now + 0.5) for d in DAYS}  # whole hours (same rounding as JS Math.round)
    # keep the weekly total exact: balance any rounding gap on the busiest / quietest day
    gap = -sum(change.values())
    if gap:
        day = max(DAYS, key=lambda d: demand[d]) if gap > 0 else min(DAYS, key=lambda d: demand[d])
        change[day] += gap
    sugg = {d: now + change[d] for d in DAYS}
    out = []
    for d in DAYS:
        out.append({"salon_id": rows.salon_id.iloc[0], "weekday": d, "booked_hours": demand[d],
                    "current_hours": now, "suggested_hours": sugg[d], "change_hours": round(sugg[d] - now, 1),
                    "busy_now_pct": R(100 * demand[d] / now), "busy_after_pct": R(100 * demand[d] / sugg[d])})
    # moves: take hours from the quietest days, give them to the busiest
    give = sorted([[o["weekday"], -o["change_hours"]] for o in out if o["change_hours"] < 0], key=lambda x: -x[1])
    take = sorted([[o["weekday"], o["change_hours"]] for o in out if o["change_hours"] > 0], key=lambda x: -x[1])
    moves = []
    for t in take:
        while t[1] > 0.05 and give:
            g = give[0]
            h = min(g[1], t[1])
            moves.append(f"{h:g} h {g[0]} -> {t[0]}")  # e.g. "3 h Tue -> Sat"
            g[1] -= h
            t[1] -= h
            if g[1] <= 0.05:
                give.pop(0)
    need = sum(demand.values()) / TARGET_BUSY
    summary = {"salon_id": rows.salon_id.iloc[0], "weekly_paid_hours": weekly,
               "weekly_booked_hours": round(sum(demand.values()), 1),
               "moves": "; ".join(moves) or "no change",
               "floater_needed_hours": max(0, R(need - weekly))}
    return out, summary


def main() -> None:
    d = recent_demand()
    d.assign(weekday=d.weekday.astype(str)).to_csv(SYN / "recent_demand.csv", index=False)
    rows, summaries = [], []
    for _, g in d.groupby("salon_id", sort=True):
        r, s = plan_salon(g)
        rows += r
        summaries.append(s)
    plan = pd.DataFrame(rows).merge(pd.DataFrame(summaries), on="salon_id")
    plan["data_label"] = "synthetic bookings + rule-based suggestion"
    plan.to_csv(SYN / "staffing_plan.csv", index=False)
    for s in summaries:
        print(f"{s['salon_id']}: {s['moves']}" + (f"  | floater +{s['floater_needed_hours']} h/week" if s["floater_needed_hours"] else ""))
    by_day = plan.groupby("weekday", sort=False)[["change_hours"]].sum().reindex(DAYS)
    print(by_day.T.to_string())


if __name__ == "__main__":
    main()
