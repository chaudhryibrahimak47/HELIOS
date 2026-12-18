"""Magnetic regime profiles and independent novelty diagnostics."""

import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from scipy.cluster.hierarchy import dendrogram
import streamlit as st

from views.shared import point_callback, evidence, weighted_rate, RESULTS, chart, export, grid, magnetic_label, table, title


def render():
    title("Magnetic Regime Explorer", "Which groups of solar regions had the highest share of major-flare windows?")
    groups, novelty = st.tabs(["Clustering", "Anomaly detection"], key="regime-tab", on_change="rerun")
    if groups.open:
        with groups:
            methods = table("clusters/comparison.csv")
            algo, pick = st.columns([1,2])
            method = algo.selectbox("Clustering algorithm", methods.algorithm)
            row = methods[methods.algorithm == method].iloc[0]
            profiles = table("clusters/profiles.csv")
            profiles = profiles[profiles.algorithm == method].sort_values("flare_prevalence", ascending=False)
            profiles["name"] = profiles.cluster.map(lambda n: f"Regime {n}" if n >= 0 else "Noise")
            names = profiles.set_index("cluster").name.to_dict()
            options = profiles.sort_values("cluster", key=lambda x: x.lt(0), kind="stable").name.tolist()
            key = f"group-{method}"
            group = pick.selectbox("Highlight a group or pick a point on the map", options, key=key)
            selected = profiles[profiles.name.eq(group)].iloc[0]
            points = table("clusters/projections.parquet", filters=[("algorithm", "==", method)])
            points["Group"] = points.cluster.map(names)
            points["Focus"] = np.where(points.Group.eq(group), group, "Other points")
            if group != "Noise":
                points.loc[points.cluster.lt(0), "Focus"] = "Noise"
            left, right = st.columns([1.5, 1])
            with left:
                fig = px.scatter(points, x="PC1", y="PC2", color="Focus", symbol="Focus",
                                 category_orders={"Focus": list(dict.fromkeys(["Other points", "Noise", group]))},
                                 color_discrete_map={"Other points": "#c9d5db", "Noise": "#58657a", group: "#ea6a12"},
                                 custom_data=["Group"], hover_name="Group", hover_data=["harp", "issue", "point_type"])
                for series in fig.data:
                    series.update(marker_size=8 if series.name == group else 5,
                                  opacity=.92 if series.name == group else .5,
                                  selectedpoints=None, unselected=dict(marker=dict(opacity=1)))
                fig.update_layout(clickmode="event+select")
                plot = f"map-{method}"
                chart(fig, 370, plot, point_callback(plot, key, options))
                st.caption(f"Map sample · {len(points):,} windows. Two PCA axes show the groups. "
                           f"{method} used the saved {int(row.embed_dims)}-dimensional embedding.")
            with right:
                baseline = weighted_rate(profiles.population, profiles.flare_prevalence)
                st.subheader("How often did a major flare follow windows in this group?")
                st.write(f"**{group}** · {selected.population:,} discovery windows")
                evidence([(group + " · M/X", selected.flare_prevalence),
                          (f"All {profiles.population.sum():,} windows", baseline)])
                st.caption(f"Difference from discovery baseline · {(selected.flare_prevalence-baseline)*100:+.2f} percentage points.")
                if (profiles.cluster < 0).any():
                    st.caption("Noise means unassigned. These windows count toward the baseline.")
            with st.expander("Inspect the group’s magnetic profile"):
                choice = st.selectbox("Profile parameter", [n for n in profiles if n.endswith("__mean")])
                st.write(f"Median window mean · **{selected[choice]:.3g}** {magnetic_label(choice.split('__')[0])}")
            with st.expander("Comparison, population and metrics"):
                st.metric("Discovered clusters", str(row.clusters))
                grid(methods)
                grid(profiles)
                export(profiles, "helios-cluster-profiles")
                if method == "DBSCAN":
                    grid(table("clusters/dbscan_point_types.csv"))
                    grid(table("clusters/dbscan_search.csv"))
                if method == "HDBSCAN":
                    grid(table("clusters/hdbscan_search.csv"))
            if method in ("K-Means", "Hierarchical"):
                st.caption("Open the diagnostics below for the elbow and stability checks." if method == "K-Means"
                           else "Open the diagnostics below for the Ward dendrogram.")
            with st.expander("Cluster diagnostics and stability"):
                if method in ("DBSCAN", "HDBSCAN"):
                    st.caption("Silhouette measures separation among assigned windows. Noise is excluded.")
                    st.metric("Assigned silhouette", f"{row.silhouette:.3f}" if np.isfinite(row.silhouette) else "Unavailable")
                if method == "K-Means":
                    search = table("clusters/kmeans_elbow.csv")
                    a, b = st.columns(2)
                    with a:
                        chart(px.line(search, x="k", y="inertia", markers=True,
                                      labels={"k": "Number of clusters", "inertia": "Within-cluster sum of squares"}), 260)
                    with b:
                        fig = px.line(search, x="k", y="silhouette", markers=True,
                                      labels={"k": "Number of clusters", "silhouette": "Discovery silhouette"})
                        fig.add_vline(x=int(row.clusters), line_color="#EA6A12", line_dash="dot")
                        chart(fig, 260)
                    st.caption(f"Balanced multi-regime selection chose k={int(row.clusters)} among k=2–8. The elbow supplies a separate compactness diagnostic.")
                    if (RESULTS / "clusters/kmeans_stability_audit.csv").is_file():
                        audit = table("clusters/kmeans_stability_audit.csv")
                        st.caption(f"Across six 80% HARP subsamples, the median adjusted Rand index was "
                                   f"{audit.adjusted_rand.median():.3f} against the original assignments.")
                if method == "Hierarchical":
                    link = table("clusters/dendrogram.csv").to_numpy()
                    tree = dendrogram(link, no_plot=True, truncate_mode="lastp", p=25)
                    fig = go.Figure(go.Scatter(x=sum([coords + [None] for coords in tree["icoord"]], []),
                                               y=sum([coords + [None] for coords in tree["dcoord"]], []),
                                               mode="lines", line={"color": "#EA6A12"}))
                    fig.update_layout(xaxis={"showticklabels": False}, yaxis_title="Ward linkage distance")
                    chart(fig, 310)
    if novelty.open:
        with novelty:
            names = {"Isolation Forest": "isolation_score", "Local Outlier Factor": "lof_score"}
            label = st.selectbox("Novelty detector", names)
            score = names[label]
            data = table("clusters/validation_anomalies.parquet")
            chart(px.histogram(data.sample(min(len(data), 5000), random_state=42), x=score,
                               nbins=60, color="flare_class", labels={"flare_class": "Archive flare label"}), 325)
            st.caption(f"Histogram · {min(len(data), 5000):,} sampled validation windows.")
            top = st.slider("Number of highest-scoring observations", 10, 200, 30, step=10)
            summary = table("clusters/anomaly_summary.csv")
            grid(summary[summary.score == score])
            columns = ["window_id", "harp", "issue", "flare_class", score]
            grid(data.nlargest(top, score)[columns])
            st.caption("Scores measure statistical novelty and are evaluated on the validation partition.")


if __name__ == "__main__":
    render()
