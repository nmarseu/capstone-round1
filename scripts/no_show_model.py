"""Module 1: explainable no-show risk score.

Trains a logistic regression (simple, explainable: every factor has one weight)
on the SYNTHETIC appointments. Uses a time split: train on Dec 2025–Aug 2026,
test on Sep–Nov 2026 (kept aside, never used for tuning).

Writes:
- data/synthetic/no_show_risk_test.csv : test appointments with risk score + risk group
- models/no_show_model_report.md        : AUC, no-show rate by risk group, factor weights
"""
from pathlib import Path

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
a = pd.read_csv(ROOT / "data/synthetic/appointments.csv", parse_dates=["appointment_date"])
a = a[a.booking_channel != "walk_in"].copy()
a["lost"] = (a.status == "no_show").astype(int)
a["noshow_eur"] = a.list_price_eur * a.lost
a["prior_no_show"] = (a.prior_no_shows > 0).map({True: "yes", False: "no"})
a["weekday"] = a.appointment_date.dt.day_name()
a["lead_time_bucket"] = pd.cut(a.lead_time_days, [-1, 3, 7, 14, 30, 999],
                               labels=["0-3 d", "4-7 d", "8-14 d", "15-30 d", "30+ d"])

FEATURES = ["prior_no_show", "is_new_customer", "reminder_sent", "booking_channel", "lead_time_bucket", "weekday", "dog_size"]
X = pd.get_dummies(a[FEATURES].astype(str), drop_first=True)
train = a.appointment_date < "2026-09-01"

model = LogisticRegression(max_iter=1000).fit(X[train], a.lost[train])
a["risk"] = model.predict_proba(X)[:, 1]
test = a[~train].copy()
auc = roc_auc_score(test.lost, test.risk)
test["risk_group"] = pd.qcut(test.risk, [0, 0.5, 0.8, 1.0], labels=["Low (50%)", "Medium (30%)", "High (20%)"])
by_group = test.groupby("risk_group", observed=True).agg(
    appointments=("lost", "size"), lost_rate=("lost", "mean"), lost_eur=("noshow_eur", "sum"))
weights = pd.Series(model.coef_[0], index=X.columns).sort_values(key=abs, ascending=False)

out = ROOT / "data/synthetic/no_show_risk_test.csv"
test[["appointment_id", "salon_id", "appointment_date", "booking_channel", "is_new_customer",
      "lead_time_days", "reminder_sent", "status", "risk", "risk_group"]].assign(
    data_label="synthetic + model output").round({"risk": 3}).to_csv(out, index=False)

(ROOT / "models").mkdir(exist_ok=True)
high = by_group.loc["High (20%)"]
share_lost_in_high = high.lost_eur / by_group.lost_eur.sum()
report = f"""# No-show risk model (Module 1)

**Data:** synthetic appointments (pre-booked only), train Dec 2025–Aug 2026 ({train.sum():,} rows),
test Sep–Nov 2026 ({(~train).sum():,} rows, kept aside).
**Model:** logistic regression. Chosen on purpose: each factor has one visible weight, so
Chleo and the salon managers can see *why* a booking is flagged. No personal data beyond
booking facts; no customer is refused service because of a score.

## How good is it (test set)
- AUC: **{auc:.2f}** (0.5 = coin flip, 1.0 = perfect)
- The **20% riskiest bookings** hold **{share_lost_in_high:.0%}** of the revenue lost to no-shows.

| Risk group | Appointments | No-show rate | Revenue lost to no-shows (EUR) |
|---|---|---|---|
""" + "\n".join(f"| {g} | {int(r.appointments):,} | {r.lost_rate:.1%} | {r.lost_eur:,.0f} |" for g, r in by_group.iterrows()) + """

## What drives the risk (largest weights first; + = more risk)
| Factor | Weight |
|---|---|
""" + "\n".join(f"| {k} | {v:+.2f} |" for k, v in weights.head(10).items()) + """

## How it is used
High-risk booking → extra reminder 24 h before + one-tap confirm. No confirmation by 18:00
the day before → slot is offered to the waitlist. **A person can always override.**
Caveat: trained on synthetic data; must be retrained on real Fellwerk bookings in the pilot.
"""
(ROOT / "models/no_show_model_report.md").write_text(report, encoding="utf-8")
print(report)
