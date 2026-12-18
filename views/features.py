"""Feature selection experiments and dimensionality reduction."""

import json
from html import escape
import plotly.express as px
import streamlit as st

from views.shared import DATA, chart, describe, export, grid, table, title

METHODS = {
    "Pearson filter": "Filters out linearly redundant features in mutual-information order.",
    "Spearman filter": "Uses rank correlation to detect monotonic redundancy.",
    "Chi-square": "Ranks discretized features using HARP-level representatives and fixed-margin resampling for sparse tables.",
    "Mutual information": "Ranks features by estimated dependence on the outcome, including nonlinear relations.",
    "SFS": "Adds one feature per step based on inner validation average precision.",
    "SBS": "Removes one feature per step based on inner validation average precision.",
    "L1 logistic": "A sparsity penalty sets some coefficients to zero.",
    "L2 coefficient ranking": "The L2 penalty shrinks coefficients. This experiment ranks their absolute values.",
    "Extra Trees (unpruned)": "Ranks features using randomized trees without pruning.",
    "Extra Trees": "Ranks the mean impurity reduction from randomized trees.",
    "Random Forest": "Ranks feature impurity reduction across train-fitted trees.",
    "Genetic algorithm": "Searches bounded subsets using selection, crossover and mutation.",
    "Particle swarm": "Searches bounded subsets using each particle's best position and the swarm's best.",
}


def render():
    title("Feature Intelligence", "Which magnetic measurements did the selection methods agree on?")
    ranking, statistics, components = st.tabs(["Selection experiments", "Statistical evidence", "Principal components"],
                                               key="feature-tab", on_change="rerun")
    if ranking.open:
        with ranking:
            scores = table("tables/feature_selection.csv")
            saved = json.loads((DATA / "metadata" / "selected.json").read_text(encoding="utf-8"))
            winner = saved["method"]
            st.caption(f"The saved model inputs come from {winner} ({len(saved['features'])} features). "
                       "Here AP measures ranking on partition 3. Classifier validation uses partition 4.")
            left, right = st.columns(2)
            method = left.selectbox("Selection method", scores.method, index=scores.method.tolist().index("Genetic algorithm"))
            others = scores.loc[scores.method.ne(method), "method"].tolist()
            alternate = right.selectbox("Compare selected features with", others,
                                        index=others.index("Particle swarm") if "Particle swarm" in others else 0)
            rows = scores.set_index("method")
            first, second = (set(rows.loc[m, "features"].split("|")) for m in (method, alternate))
            st.write(f"**{method} and {alternate} share {len(first & second)} features** "
                     f"out of {len(first | second)} distinct choices.")
            labels = {"Genetic algorithm": "GA", "Particle swarm": "PSO"}
            panels = []
            for name, items in [("Both methods chose", first & second),
                                (f"Only {labels.get(method, method)} chose", first-second),
                                (f"Only {labels.get(alternate, alternate)} chose", second-first)]:
                lines = "".join(f"<span>{escape(describe(code))}</span>" for code in sorted(items)[:12])
                panels.append(f"<article><b>{escape(name)} · {len(items)}</b>{lines or 'None'}"
                              + (f"<span>+ {len(items)-12} more below</span>" if len(items)>12 else "") + "</article>")
            st.html('<div class="feature-sets">' + ''.join(panels) + '</div>')
            with st.expander("Full selection leaderboard"):
                comparison = scores.sort_values("validation_ap").copy()
                comparison["experiment"] = comparison.method.map(
                    lambda m: "Saved" if m == winner else "Exploring" if m in (method, alternate) else "Other")
                fig = px.bar(comparison, x="validation_ap", y="method", orientation="h",
                             color="experiment", color_discrete_map={"Saved": "#EA6A12", "Exploring": "#0D9488", "Other": "#bcc8d0"},
                             hover_data=["n_features", "seconds"],
                             labels={"validation_ap": "Inner validation AP · partition 3", "method": ""})
                fig.update_yaxes(categoryorder="array", categoryarray=comparison.method.tolist())
                chart(fig.update_xaxes(rangemode="tozero"), 410)
            with st.expander("Selected feature codes and complete sets"):
                for name, items in [("Both", first & second), (method + " only", first-second),
                                    (alternate + " only", second-first)]:
                    with st.expander(f"{name} · {len(items)}", expanded=name == "Both" and len(items)<=15):
                        for code in sorted(items)[:15]:
                            st.caption(f"{describe(code)} · `{code}`")
                        if len(items) > 15:
                            st.caption("First 15 shown. Search the complete list below.")
                            st.dataframe(
                                {"Feature": sorted(items), "Measurement": [describe(i) for i in sorted(items)]},
                                hide_index=True)
                        if not items:
                            st.caption("None")
            with st.expander("How did these methods choose?"):
                for m in (method, alternate):
                    st.write(f"**{m}** · {METHODS.get(m, 'All magnetic summaries')} · "
                             f"AP {rows.loc[m, 'validation_ap']:.3f} · {rows.loc[m, 'seconds']:.2f} seconds")
                st.code("\n".join(saved["features"]))
            with st.expander("Cross-method consensus and full leaderboard"):
                grid(table("tables/feature_consensus.csv"))
                grid(scores)
                export(scores, "helios-feature-selection")
    if statistics.open:
        with statistics:
            technique = st.selectbox("Statistical analysis", ["Pearson", "Spearman", "Chi-square", "Mutual information"])
            if technique in {"Pearson", "Spearman"}:
                matrix = table(f"tables/{technique.lower()}.csv").set_index("Unnamed: 0")
                selected = st.multiselect("Summary features", matrix.columns.tolist(),
                                          default=[n for n in matrix.columns if n.endswith("__mean")])
                if selected:
                    chart(px.imshow(matrix.loc[selected, selected], zmin=-1, zmax=1, aspect="auto",
                                    color_continuous_scale="RdBu_r"), 470)
            elif technique == "Chi-square":
                st.caption("One sampled window per HARP. Sparse expected counts use fixed-margin Monte Carlo p-values.")
                grid(table("tables/chi_square.csv"))
            else:
                info = table("tables/mutual_information.csv").head(18).sort_values("mutual_information")
                chart(px.bar(info, x="mutual_information", y="feature", orientation="h",
                             labels={"mutual_information": "Estimated mutual information", "feature": ""}), 490)
                grid(table("tables/mutual_information.csv"))
    if components.open:
        with components:
            frame = table("tables/pca_variance.csv")
            chart(px.line(frame, x="component", y=["variance", "cumulative"], markers=True,
                          labels={"component": "Principal component", "value": "Variance fraction", "variable": ""}), 310)
            points = table("tables/pca_projection.parquet")
            chart(px.scatter(points.assign(outcome=points.target.map({0: "Non-major", 1: "Major"})),
                             x="PC1", y="PC2", color="outcome", opacity=.7), 360)
            grid(table("tables/pca_comparison.csv"))
            with st.expander("Component loadings"):
                grid(table("tables/pca_loadings.csv"))


if __name__ == "__main__":
    render()
