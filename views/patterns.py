"""Explore saved association and sequential discovery results."""

from html import escape

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from views.shared import MAGNETIC_SCALE, point_callback, evidence, rule_sentence, chart, export, grid, table, title


def render():
    title("Pattern Discovery", "Pick a magnetic pattern. Did major flares follow it more often than usual?")
    associations, sequences, comparison = st.tabs(["Association rules", "Sequential patterns", "Algorithm comparison"],
                                                    key="pattern-tab", on_change="rerun")
    if associations.open:
        with associations:
            raw = table("rules/association_rules.csv")
            filters = st.expander("Filter discovery rules and choose miner")
            method_col, outcome_col = filters.columns(2)
            method = method_col.selectbox("Association miner", ["Apriori", "FP-Growth"])
            conclusions = sorted(raw.consequent.unique())
            outcome = outcome_col.selectbox("Consequent", ["All", *conclusions],
                                            index=conclusions.index("Outcome=Major") + 1
                                            if "Outcome=Major" in conclusions else 0)
            values = raw[raw.algorithm == method]
            if outcome != "All":
                values = values[values.consequent == outcome]
            with filters:
                cols = st.columns(3)
                support = cols[0].slider("Minimum support", 0., .25, 0., .001, format="%.3f")
                confidence = cols[1].slider("Minimum confidence", 0., 1., 0., .01)
                lift = cols[2].slider("Minimum lift", 0., float(max(5, raw.lift.max().round() + 1)), 1., .1)
            filtered = values[(values.support >= support) & (values.confidence >= confidence) & (values.lift >= lift)]
            if filtered.empty:
                st.info("No rules match these filters.")
            else:
                choices = filtered.sort_values(["validation_lift", "validation_matches"], ascending=False).copy()
                choices.index = method + " · " + choices.antecedent + " → " + choices.consequent
                ids = choices.index.tolist()
                key = "rule-choice"
                if st.session_state.get(key) not in ids:
                    requested = st.query_params.get("rule")
                    matches = choices[choices.antecedent.eq(requested)]
                    st.session_state[key] = matches.index[0] if not matches.empty else ids[0]
                identity = st.selectbox("Inspect rule", ids, key=key)
                rule = choices.loc[identity]
                target = {"Outcome=Major": "Major flare", "Outcome=Non-major": "No major flare"}.get(
                    rule.consequent, rule.consequent.replace("Class=", "Class "))
                conditions = [rule_sentence(term) for term in rule.antecedent.split(" + ")]
                steps = "".join(f"<article><small>{'And' if i else 'When'}</small><b>{escape(term)}</b></article>"
                                for i, term in enumerate(conditions))
                result = f"{escape(target)} · {rule.validation_confidence:.2%}" if rule.validation_matches else "No matches"
                st.html(f'<div class="conditions" style="grid-template-columns:repeat({len(conditions)+1},minmax(0,1fr))">'
                        f'{steps}<article><small>Observed outcome →</small><b>{result}</b></article></div>')
                if rule.validation_matches:
                    st.subheader(f"How often did we see this outcome? · {target}")
                    evidence([(f"Matching windows · {rule.validation_joint_count:,} of {rule.validation_matches:,}", rule.validation_confidence),
                              (f"All validation windows · {rule.validation_n_observations:,}", rule.validation_consequent_support)])
                else:
                    st.info("No validation windows matched. We cannot estimate a rate.")
                with st.expander("Compare rules by support, confidence and lift"):
                    choices["identity"] = ids
                    fig = px.scatter(choices, x="support", y="confidence", color="lift", size="matches",
                                     custom_data=["identity"], hover_name="antecedent",
                                     hover_data=["consequent", "validation_lift"], color_continuous_scale=MAGNETIC_SCALE)
                    fig.update_xaxes(tickformat=".1%", title="Discovery support")
                    fig.update_yaxes(tickformat=".0%", title="Confidence")
                    fig.update_traces(marker_line_width=[3 if i == identity else 0 for i in ids],
                                      marker_line_color="#0F1D36", marker_opacity=.84)
                    fig.update_layout(clickmode="event+select")
                    plot = f"rules-{method}-{outcome}-{support}-{confidence}-{lift}"
                    chart(fig, 330, plot, point_callback(plot, key, ids))
                    st.caption(f"Pick any of {len(ids)} discovery rules. The dark ring marks your choice.")
                with st.expander("How is this measured?"):
                    st.code(identity, language=None, wrap_lines=True)
                    st.write(f"Discovery support ({rule.support:.2%}) counts windows with both the pattern and outcome "
                             f"as a share of all windows. Confidence ({rule.confidence:.1%}) is the outcome share among "
                             f"{rule.matches:,} matches. Lift ({rule.lift:.2f}×) divides confidence by the outcome rate.")
                    st.caption("Validation uses later windows from partition 4. Overlapping windows can share a flare.")
                with st.expander("View the full results and CSV"):
                    grid(filtered, len(filtered))
                    export(filtered, "helios-filtered-rules")
                with st.expander("Rule network"):
                    items = rule.antecedent.split(" + ")
                    nodes = [*items, rule.consequent]
                    xs, ys = [0] * len(items) + [1], list(range(len(items))) + [(len(items) - 1) / 2]
                    graph = go.Figure()
                    for y in ys[:-1]:
                        graph.add_trace(go.Scatter(x=[0, 1], y=[y, ys[-1]], mode="lines", line={"color": "#0D9488", "width": 2}))
                    graph.add_trace(go.Scatter(x=xs, y=ys, text=nodes, mode="markers+text",
                                               textposition="top center", textfont={"color": "#0F1D36", "size": 12},
                                               marker={"color": "#EA6A12", "size": 13, "line": {"color": "#FFFFFF", "width": 2}}))
                    graph.update_layout(showlegend=False, xaxis={"visible": False, "range": [-.45, 1.45]},
                                        yaxis={"visible": False, "range": [-.6, len(items)]})
                    chart(graph, 250)
            with st.expander("Frequent itemsets"):
                itemsets = table("rules/frequent_itemsets.csv")
                length = st.selectbox("Itemset size", sorted(itemsets.length.unique()))
                grid(itemsets[(itemsets.algorithm == method) & (itemsets.length == length)].nlargest(300, "support"))
    if sequences.open:
        with sequences:
            method = st.selectbox("Sequential miner", ["PrefixSpan", "N-gram"])
            raw = table("rules/sequential_patterns.csv")
            series = raw[raw.algorithm == method].sort_values("validation_lift", ascending=False)
            st.caption("Each 3-hour state encodes tail-aware current helicity and magnetic shear levels. "
                       + ("PrefixSpan allows gaps." if method == "PrefixSpan" else "N-gram requires consecutive states."))
            example = st.selectbox("Inspect an ordered signature", series.pattern.tolist())
            row = series.loc[series.pattern.eq(example)].iloc[0]
            positions = example.split(" → ")
            st.html('<div class="sequence-track">' + "".join(
                f'<div><span>State {i+1}</span><strong>{escape(token.replace("/", " · "))}</strong></div>'
                for i, token in enumerate(positions)) + '</div>')
            if not row.validation_matches:
                st.info("No matching validation windows. Confidence and lift are undefined.")
            a, b, c = st.columns(3)
            a.metric("Validation matches", f"{row.validation_matches:,}")
            b.metric("Validation confidence", f"{row.validation_confidence:.1%}" if row.validation_matches else "—")
            c.metric("Validation lift", f"{row.validation_lift:.2f}×" if row.validation_matches else "—")
            grid(series[["pattern", "antecedent_support", "confidence", "lift", "validation_matches",
                         "validation_confidence", "validation_lift"]])
            export(series, "helios-sequences")
    if comparison.open:
        with comparison:
            grid(table("rules/algorithm_comparison.csv"))
            grid(table("rules/discretization.csv"))


if __name__ == "__main__":
    render()
