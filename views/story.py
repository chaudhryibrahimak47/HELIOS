"""Shared classroom comparisons, drawn from the final experiment tables."""
from html import escape
from urllib.parse import quote

import streamlit as st

from views.shared import table, tradeoff


def featured():
    rules = table("rules/association_rules.csv")
    return rules[(rules.algorithm == "Apriori") & (rules.consequent == "Outcome=Major")].sort_values(
        ["validation_lift", "validation_matches"], ascending=False).iloc[0]


def findings(rule):
    a, c, ci = tradeoff()
    matches = round(100 * rule.validation_confidence)
    baseline = round(100 * rule.validation_consequent_support)
    note = ("Small gain, but the uncertainty range includes zero."
            if ci.lower_95 <= 0 <= ci.upper_95 else "The uncertainty range excludes zero.")
    cards = [
        ("What pattern stood out?", f"{matches} in 100", "Matching windows followed by a major flare",
         f"Compare with about {baseline} in 100 across all validation windows.",
         "Inspect the rule", "./patterns?rule=" + quote(rule.antecedent, safe="")),
        ("Did extra signals improve ranking?", f"{a.average_precision:.3f} → {c.average_precision:.3f}",
         "Average precision on the final test", "Conventional → integrated. " + note,
         "Compare rankings", "./prediction?compare=ranking"),
        ("How often were alerts right?", f"{a.precision_at_hss:.0%} vs {c.precision_at_hss:.0%}",
         "Conventional vs integrated", "Correct alerts on the same test at each model’s HSS cutoff chosen on validation.",
         "Compare alerts", "./prediction?compare=alerts"),
    ]
    body = "".join(f'<a href="{url}"><b>{q}</b><strong>{value}</strong><b>{label}</b>'
                   f'<span>{copy}</span><em>{link} →</em></a>' for q,value,label,copy,link,url in cards)
    st.html(f'<section class="discover">{body}</section>')


def dots(rule):
    def panel(label, rate, positives, total):
        circles = "".join('<i class="hit"></i>' if n < round(rate*100) else '<i></i>' for n in range(100))
        return (f'<div><b>{label}</b><section aria-hidden="true">{circles}</section>'
                f'<strong>{rate:.2%}</strong> · {positives:,} of {total:,}</div>')

    total = rule.validation_n_observations
    base = rule.validation_consequent_support
    st.html('<div class="dot-pair">' +
            panel("All validation windows", base, round(base*total), total) +
            panel("Windows matching this pattern", rule.validation_confidence,
                  rule.validation_joint_count, rule.validation_matches) + '</div>')


def comparison(split, policy, focus):
    rows = table("metrics/ablation.csv")
    rows = rows[rows.split.eq(split)].sort_values("model")
    cards = []
    for key, heading, field, fmt in [
        ("ranking", "Which model ranked windows best?", "average_precision", ".3f"),
        ("alerts", "How many alerts were right?", "precision_at_hss" if policy == "HSS" else "precision", ".1%"),
    ]:
        bars = "".join(f'<div><b>{escape(row.model)}</b><strong>{row[field]:{fmt}}</strong></div>'
                       f'<section><i style="width:{row[field]*100:.5f}%"></i></section>'
                       for _,row in rows.iterrows())
        label = "Average precision · higher scores put more major flares near the top" if key == "ranking" else f"Precision · share of correct alerts at {policy}"
        cards.append(f'<article class="{"focus" if key==focus else ""}"><b>{heading}</b><p>{label}</p>{bars}</article>')
    st.html('<div class="abc">' + ''.join(cards) + '</div>')
    st.caption(f"{split} · Same XGBoost settings. B adds patterns to A. C also adds magnetic groups and anomaly scores. "
               f"Each model’s {policy} cutoff was chosen on validation.")
    if split == "Test":
        a,c,ci = tradeoff()
        st.write(f"**Ranking change {c.average_precision-a.average_precision:+.3f}** · Paired 95% range "
                 f"{ci.lower_95:+.3f} to {ci.upper_95:+.3f}. " +
                 ("The range includes zero, so the gain is uncertain." if ci.lower_95 <= 0 <= ci.upper_95 else ""))

