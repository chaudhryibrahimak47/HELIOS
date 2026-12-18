"""Mission overview with audit-backed archive and research indicators."""

from views.story import featured, findings, dots

import pandas as pd
import plotly.express as px
import streamlit as st

from src.common import config
from views.shared import DATA, FLARE_COLORS, asset, chart, glyph, grid, magnetic_label, read, rarity, svg_uri, table


@st.cache_data(show_spinner=False)
def archive_timeline(paths_and_stamps):
    data = pd.concat([
        pd.read_parquet(path, columns=["issue", "target", "harp", "USFLUX__mean", "MEANSHR__mean"])
        for path, _ in paths_and_stamps
    ], ignore_index=True)
    data["month"] = data.issue.dt.to_period("M").dt.to_timestamp()
    monthly = data.groupby("month", as_index=False).agg(
        major=("target", "sum"), windows=("target", "size"),
        flux=("USFLUX__mean", "median"), shear=("MEANSHR__mean", "median"),
    )
    monthly["prevalence"] = monthly.major / monthly.windows
    return monthly, data.harp.nunique()


def hero():
    fixed_orbit = svg_uri("""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 450 450" fill="none">
      <circle cx="225" cy="225" r="182" stroke="#B45309" stroke-opacity=".42" stroke-dasharray="3 6"/>
      <circle cx="225" cy="225" r="203" stroke="#0F1D36" stroke-opacity=".18"/>
      </svg>""")
    moving_orbit = svg_uri("""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 450 450" fill="none">
      <ellipse cx="225" cy="225" rx="210" ry="154" stroke="#EA6A12" stroke-opacity=".55" stroke-width="1.4"/>
      <ellipse cx="225" cy="225" rx="208" ry="126" stroke="#0D9488" stroke-opacity=".42" transform="rotate(36 225 225)"/>
      <path d="M40 239c70-167 292-181 370-10M58 300c101 120 290 112 343-31" stroke="#D97706" stroke-opacity=".45"/>
      <circle cx="407" cy="303" r="4" fill="#EA6A12"/>
      <circle cx="61" cy="126" r="3" fill="#0D9488"/>
      </svg>""")
    st.html(f"""<section class="mission-hero" aria-labelledby="helios-mission">
      <div class="mission-copy">
        <img class="mission-wordmark" src="{asset('helios-light.webp')}" alt="HELIOS Solar Intelligence System">
        <h1 id="helios-mission">Mission Control</h1>
        <p>Can 12 hours of magnetic measurements help us spot a major solar flare in the next 24 hours?</p>
        <a class="mission-action" href="./prediction?demo=1">{glyph('bolt-light')} Try a historical forecast <span aria-hidden="true">↗</span></a>
      </div>
      <figure class="solar-stage">
        <div class="solar-glow" aria-hidden="true"></div>
        <img class="solar-field" src="{fixed_orbit}" alt="" aria-hidden="true">
        <img class="solar-field solar-loop" src="{moving_orbit}" alt="" aria-hidden="true">
        <img class="solar-image" src="{asset('solar-illustration.webp')}" alt="Illustration of the solar photosphere and corona">
        <div class="solar-dust" aria-hidden="true"></div>
        <figcaption class="solar-legend">Solar illustration · historical benchmark</figcaption>
      </figure>
    </section>""")


def render():
    settings = config("dataset")
    paths = [DATA / "processed" / f"windows_{i}.parquet" for i in range(1, 6)]
    stats = table("tables/partition_statistics.csv")
    year = f"{pd.to_datetime(stats['first']).min().year}–{pd.to_datetime(stats['last']).max().year}"
    hero()
    rule = featured()
    st.subheader("What HELIOS found")
    findings(rule)
    st.subheader("How often did a major flare follow?")
    st.write("The pattern combines an extreme swing in net current helicity with unusually high magnetic flux near opposite polarities.")
    st.write("Each grid represents 100 windows at the observed rate. One window covers 12 hours in one region. Overlapping windows can describe the same flare.")
    dots(rule)
    st.subheader(f"Explore the SWAN-SF archive · {year}")
    st.caption(f"{len(paths)} partitions · {settings['cadence_minutes']}-minute cadence · "
               f"{table('metrics/classification.csv').model.nunique()} model configurations")
    for path in paths:
        if not path.is_file():
            read(path)
    monthly, harps = archive_timeline(tuple((path, path.stat().st_mtime_ns) for path in paths))
    rarity(stats)
    activity, splits, magnetic = st.tabs(["Activity and flare labels", "Partition cohorts", "Magnetic evolution"],
                                         key="mission-insights", on_change="rerun")
    if activity.open:
        with activity:
            left, right = st.columns([1.7, 1])
            with left:
                st.markdown("**Monthly M/X window prevalence**")
                years = sorted(monthly.month.dt.year.unique().tolist())
                period = st.selectbox("Compare a year with the archive", years, index=len(years)//2)
                part = monthly[monthly.month.dt.year == period]
                base = monthly.major.sum() / monthly.windows.sum()
                st.write(f"**{period} · {part.major.sum()/part.windows.sum():.2%}** "
                         f"({part.major.sum():,} of {part.windows.sum():,} windows) · Archive {base:.2%}")
                fig = px.area(monthly, x="month", y="prevalence", hover_data=["major", "windows"],
                              labels={"month": "Forecast issue month (UTC)", "prevalence": "M/X windows",
                                      "windows": "Benchmark windows", "major": "M/X-labeled windows"})
                fig.update_yaxes(tickformat=".0%", rangemode="tozero")
                fig.update_traces(fillcolor="rgba(234, 106, 18, 0.16)", line_color="#EA6A12",
                                  hovertemplate="%{x|%B %Y}<br>M/X share %{y:.2%}<br>%{customdata[0]:,} M/X of %{customdata[1]:,} windows<extra></extra>")
                fig.add_hline(y=base, line_color="#0D9488", line_dash="dot")
                fig.add_vrect(x0=f"{period}-01-01", x1=f"{period+1}-01-01", fillcolor="#0D9488", opacity=.13, line_width=0)
                chart(fig, 310, "mission-activity")
            with right:
                st.markdown("**Strongest flare class by window**")
                freq = stats.filter(regex="^class_").sum().rename_axis("Class").reset_index(name="Windows")
                freq.Class = freq.Class.str.removeprefix("class_")
                fig = px.bar(freq, x="Class", y="Windows", color="Class", log_y=True,
                             color_discrete_map=FLARE_COLORS, labels={"Windows": "Labeled windows (log₁₀ axis)"},
                             category_orders={"Class": ["FQ", "B", "C", "M", "X"]})
                chart(fig.update_layout(showlegend=False), 310, "mission-classes")
    if splits.open:
        with splits:
            cohorts = table("tables/split_population.csv")
            grouped = cohorts.groupby(["partition", "role"], as_index=False)[["original", "retained"]].sum()
            bars = grouped.melt(id_vars=["partition", "role"], var_name="Cohort", value_name="Windows")
            chart(px.bar(bars, x="partition", y="Windows", color="Cohort", hover_data=["role"],
                         barmode="group", labels={"partition": "Chronological partition"}).update_xaxes(dtick=1),
                  310, "mission-partitions")
            grid(grouped)
    if magnetic.open:
        with magnetic:
            parameter = st.selectbox("Magnetic parameter", ["USFLUX", "MEANSHR"])
            field = {"USFLUX": "flux", "MEANSHR": "shear"}[parameter]
            chart(px.line(monthly, x="month", y=field, hover_data=["windows"],
                          labels={"month": "Forecast issue month (UTC)", field: "Monthly median " + magnetic_label(parameter)}),
                  310, "mission-magnetic")
            st.caption("Monthly median of the trusted-measurement mean for each benchmark window.")


if __name__ == "__main__":
    render()
