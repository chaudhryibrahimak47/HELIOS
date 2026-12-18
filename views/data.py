"""Filtered benchmark exploration and data quality diagnostics."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.features import DISPLAY_PARAMETERS, PARAMETERS
from views.shared import DATA, chart, export, grid, describe, magnetic_label, read, table, title, trace


def render():
    title("Data Observatory", "How did magnetic measurements differ before major flares?")
    with st.expander("Filter by partition, dates, flare label or region"):
        if st.button("Reset filters and window"):
            st.session_state["obs-version"] = st.session_state.get("obs-version", 0) + 1
        version = st.session_state.get("obs-version", 0)
        col1, col2, col3 = st.columns(3)
        p = col1.selectbox("Partition", range(1, 6), key=f"partition-{version}")
        metadata = ["window_id", "harp", "issue", "flare_class", "magnitude", "trusted_points"]
        headings = {f"{name}__mean": name for name in PARAMETERS}
        windows = read(DATA / "processed" / f"windows_{p}.parquet", columns=[*metadata, *headings])
        label = col2.multiselect("Flare label", sorted(windows.flare_class.unique()), key=f"class-{version}-{p}")
        harp = col3.selectbox("Active region (HARP)", [None, *sorted(windows.harp.unique())],
                             key=f"region-{version}-{p}", format_func=lambda x: "All regions" if x is None else str(x))
        start, end = windows.issue.min().date(), windows.issue.max().date()
        dates = st.date_input("Forecast issue dates (UTC)", (start, end), min_value=start, max_value=end,
                              key=f"observatory-dates-{version}-{p}")
    if len(dates) == 2:
        windows = windows[windows.issue.ge(pd.Timestamp(dates[0])) &
                          windows.issue.lt(pd.Timestamp(dates[1]) + pd.Timedelta(days=1))]
    if label:
        windows = windows[windows.flare_class.isin(label)]
    if harp is not None:
        windows = windows[windows.harp == harp]
    overview, quality, dictionary = st.tabs(["Filtered windows", "Preprocessing and quality", "Data dictionary"],
                                             key="observatory-tab", on_change="rerun")
    if overview.open:
        with overview:
            if windows.empty:
                st.info("No windows match these filters.")
            else:
                visible = windows.sort_values("issue").rename(columns=headings)
                feature = st.selectbox("Magnetic window mean", PARAMETERS, key=f"parameter-{version}")
                unit = table("tables/data_dictionary.csv").set_index("column").loc[feature, "unit"]
                st.write(f"**{describe(feature)}** · {unit} · Partition {p}")
                major = visible.flare_class.isin(["M", "X"])
                visible["Outcome"] = major.map({True: "M/X", False: "Other"})
                groups = visible.groupby("Outcome")[feature]
                if major.nunique() == 1:
                    st.info(f"Only {visible.Outcome.iloc[0]} windows remain. Clear filters to compare both groups.")
                medians = groups.median()
                if len(medians) == 2 and medians.notna().all():
                    direction = "higher" if medians["M/X"] > medians["Other"] else "lower" if medians["M/X"] < medians["Other"] else "the same"
                    st.write(f"The median {feature} was **{direction}** before major flares.")
                summary = groups.agg(["median", "count"]).dropna().reset_index()
                summary["Group"] = summary.Outcome.map({"M/X":"Major flare", "Other":"No major flare"})
                if not summary.empty:
                    fig = px.bar(summary, x="Group", y="median", color="Outcome", text_auto=".3g",
                                 color_discrete_map={"M/X":"#EA6A12", "Other":"#0D9488"},
                                 labels={"median":f"Median · {unit}", "Group":""})
                    fig.update_traces(textposition="outside", cliponaxis=False, textfont_size=18)
                    chart(fig.update_layout(showlegend=False), 230)
                    st.caption(" · ".join(f"{r.Group} · {r.count:,} windows" for r in summary.itertuples()))
                else:
                    st.info("No trusted values for this measurement. Choose another measurement.")
                with st.expander("Compare the full distributions"):
                    fig = px.ecdf(visible.dropna(subset=[feature]), x=feature, color="Outcome", line_dash="Outcome",
                                  color_discrete_map={"M/X": "#EA6A12", "Other": "#0D9488"},
                                  labels={feature: f"{feature} ({unit})"})
                    fig.update_yaxes(title="Share at or below", tickformat=".0%")
                    chart(fig, 315)
                    st.caption("Each line reaches 100% of its own group. Compare the lines halfway up to see the medians.")
                if st.toggle("Inspect the magnetic trace", key=f"trace-{version}"):
                    region = st.selectbox("Choose a matching HARP", visible.harp.unique())
                    choices = visible[visible.harp == region].set_index("window_id")
                    wid = st.selectbox("Window preview", choices.index.tolist(),
                                       format_func=lambda w: f'#{w} · {choices.loc[w, "issue"]} UTC')
                    item = choices.loc[wid]
                    st.write(f"Window {wid} · Issued {item.issue} UTC · {item.Outcome} · {feature} mean {item[feature]:.3g}")
                    records = trace(wid, p)
                    series = feature if feature in DISPLAY_PARAMETERS else st.selectbox(
                        "This parameter has summaries only. Choose a stored trace", DISPLAY_PARAMETERS)
                    st.caption(describe(series))
                    chart(px.line(records, x="timestamp", y=series, markers=True,
                                  labels={"timestamp": "Observation time (UTC)", series: magnetic_label(series)}))
                    with st.expander("Trace records"):
                        grid(records)
                with st.expander("Matching records and CSV", on_change="rerun") as details:
                    st.metric("Matching windows", f"{len(visible):,}")
                    st.caption(f"{visible.harp.nunique():,} regions · {major.sum():,} major windows")
                    if details.open:
                        grid(visible)
                        export(visible, f"helios-partition-{p}")
    if quality.open:
        with quality:
            masks = table("tables/column_quality.csv")
            masks = masks[(masks.partition == p) & masks.column.isin(PARAMETERS)]
            st.markdown("**Magnetic values missing before and after the trust mask**")
            q1, q2, q3 = st.columns(3)
            q1.metric("Missing selected magnetic cells", f"{masks.missing_raw.sum():,.0f}")
            q2.metric("After trust mask", f"{masks.missing_after_quality_mask.sum():,.0f}")
            dataset = table("tables/partition_statistics.csv").set_index("partition")
            q3.metric("Untrusted records", f"{dataset.loc[p, 'untrusted']:,}")
            chart(px.bar(masks, x="column", y=["missing_raw", "missing_after_quality_mask"], barmode="group",
                         labels={"column": "Magnetic parameter", "value": "Measurement cells", "variable": "Stage"}))
            grid(table("tables/preprocessing_comparison.csv"))
            pop = table("tables/split_population.csv")
            grid(pop[pop.partition == p])
            st.markdown("**Training Pearson correlations**")
            matrix = table("tables/pearson.csv").set_index("Unnamed: 0")
            names = [n for n in headings if n in matrix.index]
            chart(px.imshow(matrix.loc[names, names], zmin=-1, zmax=1,
                            color_continuous_scale="RdBu_r", aspect="auto"), 380)
    if dictionary.open:
        with dictionary:
            schema = table("tables/data_dictionary.csv")
            grid(schema)
            export(schema, "helios-data-dictionary")


if __name__ == "__main__":
    render()
