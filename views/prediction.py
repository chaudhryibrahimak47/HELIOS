"""Model leaderboard and actual frozen inference for held-out inputs."""

import numpy as np
import plotly.graph_objects as go
from views.story import comparison
from src.features import DISPLAY_PARAMETERS
from views.shared import trace, magnetic_label, describe, tradeoff, verdict, point_callback
import plotly.express as px
import streamlit as st

from views.shared import case_picker, case_summary, chart, current_window, diagnostics, export, grid, section, table, title


def counts(row, policy):
    if policy == "TSS":
        return np.array([[row.tn, row.fp], [row.fn, row.tp]], dtype=int)
    if row.split != "Test":
        return None
    scores = table("predictions/test_scores.parquet", columns=["window_id", "predicted_hss"],
                   filters=[("model", "==", row.model)])
    cases = table("predictions/test_context.parquet", columns=["window_id", "target"])
    joined = cases.merge(scores, on="window_id", validate="one_to_one")
    if len(joined) != row.n_windows:
        raise ValueError("Incomplete test scores")
    return np.bincount(2 * joined.target.astype(int) + joined.predicted_hss.astype(int),
                       minlength=4).reshape(2, 2)


def render():
    focus = st.query_params.get("compare")
    linked = focus in ("ranking", "alerts")
    st.title("Flare Prediction")
    metrics = table("metrics/classification.csv")
    leader = metrics[metrics.split.eq("Validation")].nlargest(1, "average_precision").iloc[0]
    default = "Historical prediction" if st.query_params.get("demo") == "1" else "Model evaluation"
    leaderboard, historical = st.tabs(["Model evaluation", "Historical prediction"], default=default, key="prediction-tab", on_change="rerun")
    if leaderboard.open:
        st.session_state.stage = 0
        with leaderboard:
            left, right = st.columns(2)
            split = left.selectbox("Evaluation partition", ["Validation", "Test"], index=int(linked))
            policy = right.radio("Threshold policy", ["TSS", "HSS"], horizontal=True, index=int(linked))
            comparison(split, policy, focus)
            values = metrics[metrics.split == split].sort_values("average_precision", ascending=False)
            models = values.model.tolist()
            model = st.selectbox("Inspect classifier", models, index=models.index("Model C · Integrated" if linked else leader.model), key="rank-model")
            selected = values[values.model == model].iloc[0]
            takeaway = (f"**{leader.model}** led partition 4 validation with "
                        f"{leader.average_precision:.3f} average precision (AP).")
            if model != leader.model or split == "Test":
                takeaway += (f" {model} ranks **#{models.index(model)+1}** on "
                             f"{split.lower()} with AP {selected.average_precision:.3f}.")
            st.write(takeaway)
            rank = px.bar(values, x="average_precision", y="model", orientation="h", custom_data=["model"],
                          labels={"average_precision": "Average precision (AP)", "model": ""})
            rank.update_traces(marker_color=["#EA6A12" if m == model else "#0D9488" if m == leader.model
                                             else "#b5c6d1" for m in models], texttemplate="%{x:.3f}", textposition="outside")
            rank.update_yaxes(autorange="reversed")
            rank.update_xaxes(range=[0, values.average_precision.max()*1.32])
            rank.update_layout(clickmode="event+select")
            key = f"rank-{split}"
            chart(rank, 440, key, point_callback(key, "rank-model", models))
            with st.expander("View the full leaderboard and CSV"):
                grid(values)
                export(values, f"helios-{split.lower()}-evaluation")
            section("How many alerts were right?", f"{model} · {split} · Both thresholds were chosen on validation.")
            hss = policy == "HSS"
            cut = selected.hss_threshold if hss else selected.threshold
            precision = selected.precision_at_hss if hss else selected.precision
            recall = selected.recall_at_hss if hss else selected.recall
            matrix = counts(selected, policy)
            st.markdown(f"**{policy} threshold {cut:.5g}** · Correct alerts (precision) {precision:.1%} · "
                        f"Major windows caught (recall) {recall:.1%}")
            if matrix is not None:
                tn, fp, fn, tp = matrix.flatten()
                st.write(f"**{tp:,}** major windows caught · **{fn:,}** missed · **{fp:,}** false alerts")
            columns = st.columns([1.15, 1])
            curves = table("metrics/curves.parquet", filters=[("model", "==", model), ("split", "==", split)])
            with columns[0]:
                options = {"Precision–recall": "PR", "ROC": "ROC"}
                if "Calibration" in curves.curve.values:
                    options["Calibration reliability"] = "Calibration"
                if split == "Validation":
                    options["Threshold versus TSS"] = "Threshold TSS"
                    if "Threshold HSS" in curves.curve.values:
                        options["Threshold versus HSS"] = "Threshold HSS"
                name = st.selectbox("Curve", options)
                subset = curves[curves.curve == options[name]]
                xlabel, ylabel = {
                    "PR": ("Recall", "Precision"),
                    "ROC": ("False positive rate", "True positive rate"),
                    "Calibration": ("Mean predicted probability", "Observed M/X frequency"),
                    "Threshold TSS": ("Score threshold", "TSS"),
                    "Threshold HSS": ("Score threshold", "HSS"),
                }[options[name]]
                fig = px.line(subset, x="x", y="y", labels={"x": xlabel, "y": ylabel},
                              markers=options[name] == "Calibration")
                if options[name] == "PR":
                    fig.add_scatter(x=[recall], y=[precision], mode="markers", name=policy,
                                    marker=dict(size=11, color="#0D9488"), showlegend=False)
                    fig.add_hline(y=selected.prevalence, line_dash="dash", line_color="#8396aa")
                elif options[name] in {"ROC", "Calibration"}:
                    fig.add_shape(type="line", x0=0, x1=1, y0=0, y1=1, line={"dash": "dash", "color": "#8396aa"})
                elif options[name] == "Threshold HSS" and "hss_threshold" in selected.index:
                    fig.add_vline(x=selected.hss_threshold, line_dash="dash", line_color="#8396aa")
                else:
                    fig.add_vline(x=selected.threshold, line_dash="dash", line_color="#8396aa")
                chart(fig, 350)
            with columns[1]:
                if matrix is None:
                    st.info("Validation HSS has aggregate metrics only. Switch to Test for individual alert counts.")
                    st.metric("Heidke skill score", f"{selected.hss_at_hss:.3f}")
                else:
                    st.caption(f"{model} · {split} · {policy} threshold {cut:.5g}")
                    fig = px.imshow(matrix, x=["No alert", "Alert"], y=["Other", "M/X"],
                                    text_auto=",d", aspect="auto", labels={"x": "Model call", "y": "Recorded"},
                                    color_continuous_scale=["#FDF8EF", "#FCD34D", "#EA6A12", "#9A3412"])
                    chart(fig.update_layout(coloraxis_showscale=False), 320)
            with st.expander("How is this measured?"):
                st.write("Precision is the share of alerts that were correct. Recall is the share of major windows caught. "
                         "True Skill Statistic (TSS) subtracts the false positive rate from recall. "
                         "Heidke Skill Score (HSS) measures agreement beyond chance. "
                         "The dashed precision–recall line shows the major-window share.")
            section("Did extra magnetic information help?", "A uses conventional features. B adds patterns. C also adds regimes and anomaly scores.")
            saved = table("metrics/ablation.csv")
            saved = saved[saved.split == split].sort_values("model")
            labels = {"Ranking · AP": "average_precision", "Correct alerts · precision at HSS": "precision_at_hss",
                      "F1 at HSS": "f1_at_hss"}
            label = st.radio("Compare A, B and C", labels, horizontal=True, index=int(focus == "alerts"))
            field = labels[label]
            fig = px.bar(saved, x=field, y="model", orientation="h", text_auto=".3f" if field == "average_precision" else ".1%",
                         labels={field: f"{split} · {label}", "model": ""})
            fig.update_yaxes(autorange="reversed")
            chart(fig, 235)
            a, c = saved.iloc[0], saved.iloc[-1]
            metric = {"average_precision": "average precision", "precision_at_hss": "alert precision at HSS",
                      "f1_at_hss": "F1 at HSS"}[field]
            direction = "higher" if c[field] > a[field] else "lower"
            difference = abs(c[field] - a[field])
            gap = f"{difference*100:.1f} percentage points" if field == "precision_at_hss" else f"{difference:.3f}"
            st.write(f"On {split.lower()} windows, Model C’s {metric} was **{gap} {direction}** than Model A’s."
                     if difference else f"Models A and C had the same {metric}.")
            if split == "Test":
                a, c, ci = tradeoff()
                delta = c.average_precision - a.average_precision
                fig = go.Figure(go.Scatter(x=[delta], y=["C − A"], mode="markers",
                    error_x=dict(type="data", symmetric=False, array=[ci.upper_95-delta],
                                 arrayminus=[delta-ci.lower_95], color="#0D9488", thickness=4)))
                fig.add_vline(x=0, line_dash="dot", line_color="#0F1D36")
                fig.update_xaxes(title="Test AP change · paired 95% HARP bootstrap interval")
                chart(fig, 170)
                st.write(verdict())
                st.caption(f"At HSS, each correct alert came with {(1-a.precision_at_hss)/a.precision_at_hss:.2f} "
                           f"false alerts for A and {(1-c.precision_at_hss)/c.precision_at_hss:.2f} for C.")
                st.caption(f"We resampled {int(ci.harp_groups)} active regions together across models "
                           f"over {int(ci.bootstrap_replicates)} draws.")
            with st.expander("Slice-based error analysis (Held-out Test)"):
                slices = table("metrics/slice_analysis.csv")
                slice_model = st.selectbox("Slice analysis model", sorted(slices.model.unique()))
                grid(slices[slices.model == slice_model])
            with st.expander("XGBoost regularization tuning and Linear (LDA) ablation"):
                grid(table("metrics/xgb_tuning.csv"))
                grid(table("metrics/linear_ablation.csv"))
    if historical.open:
        with historical:
            controls = st.expander("Change case, model or magnetic measurement")
            models = metrics[metrics.split.eq("Validation")].sort_values("average_precision", ascending=False).model.tolist()
            use = controls.selectbox("Frozen model", models)
            with controls:
                region, cursor = case_picker(use)
            row = region.iloc[cursor]
            window = current_window(row.window_id)
            identity = (use, int(row.window_id))
            if st.session_state.get("case_id") != identity:
                st.session_state.case_id = identity
                st.session_state.stage = 0
            records = trace(row.window_id)
            records = records[(records.timestamp >= row.start) & (records.timestamp < row.issue)]
            field = controls.selectbox("Inspect the magnetic trace", DISPLAY_PARAMETERS)
            st.write(f"**Region {row.harp}** · {row.issue} UTC · {describe(field)} · Last 12 hours")
            history = px.line(records, x="timestamp", y=field, markers=True,
                          labels={field: magnetic_label(field), "timestamp": "Observation time (UTC)"})
            history.update_xaxes(range=[row.start, row.issue])
            chart(history, 250)
            st.subheader("Would you raise an alert?")
            if st.session_state.stage == 0:
                st.button("Reveal the model’s call", type="primary", on_click=st.session_state.update, args=({"stage": 1},))
            if st.session_state.stage:
                st.caption(f"{use} · Historical forecast")
                if case_summary(window, use, f"outcome-{use}-{row.window_id}", score_delta=row.score):
                    with st.expander("Inspect the model inputs"):
                        diagnostics(window)


if __name__ == "__main__":
    render()
