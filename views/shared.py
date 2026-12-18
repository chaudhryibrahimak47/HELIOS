"""Cached artifact access and shared presentation for the seven pages."""

import base64
from html import escape
import json

import joblib
import pandas as pd
import plotly.express as px
import streamlit as st
from threadpoolctl import threadpool_limits

from src.common import DATA, MODELS, REPORTS, RESULTS, ROOT
from src.features import PARAMETERS

COLORS = ["#EA6A12", "#0D9488", "#1D4ED8", "#D97706", "#DC2626", "#6D28D9", "#0284C7"]
FLARE_COLORS = {"FQ": "#64748B", "A": "#94A3B8", "B": "#2563EB", "C": "#0D9488",
                "M": "#EA580C", "X": "#DC2626", "Non-major": "#0284C7", "Major": "#EA580C"}
MAGNETIC_SCALE = [[0, "#E0F2FE"], [.32, "#0D9488"], [.68, "#F59E0B"], [1, "#C2410C"]]
px.defaults.color_discrete_sequence = COLORS
px.defaults.color_discrete_map = FLARE_COLORS
px.defaults.color_continuous_scale = MAGNETIC_SCALE

UNITS = {"USFLUX": "Mx", "TOTUSJH": "G²/m", "TOTPOT": "erg/cm", "TOTUSJZ": "A",
         "MEANSHR": "°", "MEANGAM": "°", "MEANGBT": "G/Mm", "R_VALUE": "log₁₀ flux proxy"}


@st.cache_data(show_spinner=False)
def _read(path, stamp, columns, filters):
    if path.suffix == ".parquet":
        return pd.read_parquet(path, columns=columns, filters=filters)
    return pd.read_csv(path, usecols=columns)


def read(path, columns=None, filters=None):
    if not path.is_file():
        st.info(f"Artifact unavailable ({path.name}). Run the offline pipeline to generate it.")
        st.code("python scripts/run_pipeline.py", language="powershell")
        st.stop()
    return _read(path, path.stat().st_mtime_ns, columns, filters)


def table(name, **kwargs):
    return read(RESULTS / name, **kwargs)


@st.cache_resource(show_spinner=False)
def _load(path, stamp):
    return joblib.load(path)


def model_file(name):
    path = MODELS / name
    if not path.is_file():
        st.info(f"Model file unavailable ({name}). Run the training phase to restore it.")
        st.stop()
    return _load(path, path.stat().st_mtime_ns)


def registry():
    path = MODELS / "registry.json"
    if not path.is_file():
        st.info("Trained model registry is unavailable. Run the offline training phase.")
        st.stop()
    return json.loads(path.read_text(encoding="utf-8"))


def report(name):
    path = REPORTS / f"{name}.md"
    if path.is_file():
        st.markdown(path.read_text(encoding="utf-8"))
    else:
        st.info("This research report will be available after the reporting phase.")


@st.cache_data(show_spinner=False)
def _asset_uri(path, stamp):
    return "data:image/webp;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def asset(name):
    path = ROOT / "assets" / name
    return _asset_uri(path, path.stat().st_mtime_ns)


def logo(width):
    st.html(f'<img class="helios-logo" src="{asset("helios-light.webp")}" '
            f'width="{width}" alt="HELIOS project logo">')


def title(heading, description):
    st.title(heading)
    st.write(description)
    st.html('<div class="page-rule" aria-hidden="true"></div>')


def section(heading, description):
    st.html(f'<div class="section-heading"><h2>{escape(heading)}</h2><p>{escape(description)}</p></div>')


def glyph(name):
    paths = {
        "layers": '<path d="m12 3 9 5-9 5-9-5 9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5"/>',
        "scope": '<circle cx="12" cy="12" r="7"/><path d="M12 2v6m0 8v6M2 12h6m8 0h6"/>',
        "bolt": '<path d="m13 2-9 12h7l-1 8 10-12h-7l1-8Z"/>',
        "pulse": '<path d="M2 12h5l2-6 4 12 2-6h7"/>',
        "nodes": '<circle cx="6" cy="12" r="3"/><circle cx="18" cy="5" r="3"/><circle cx="18" cy="19" r="3"/><path d="m9 10 6-4m-6 8 6 4"/>',
        "orbit": '<circle cx="12" cy="12" r="4"/><ellipse cx="12" cy="12" rx="11" ry="6" transform="rotate(-35 12 12)"/>',
        "award": '<circle cx="12" cy="9" r="5"/><path d="m9 13-2 8 5-2 5 2-2-8"/>',
        "chart": '<path d="M4 4v16h16M7 15l4-5 3 2 5-6"/>',
    }
    stroke = "#FFFFFF" if name.endswith("-light") else ("#0F1D36" if name.endswith("-dark") else "#C2410C")
    base = name.removesuffix("-light").removesuffix("-dark")
    markup = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
              f'stroke="{stroke}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
              f'{paths[base]}</svg>')
    return f'<img class="helios-glyph" src="{svg_uri(markup)}" alt="" aria-hidden="true">'


def svg_uri(markup):
    return "data:image/svg+xml;base64," + base64.b64encode(markup.encode("utf-8")).decode("ascii")


def magnetic_label(parameter):
    return f"{parameter} ({UNITS[parameter]})" if parameter in UNITS else parameter


def chart(fig, height=340, key=None, on_select='ignore'):
    fig.update_layout(
        template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, Segoe UI, system-ui, sans-serif", color="#0F1D36", size=12),
        title_font=dict(color="#0F1D36", size=14),
        margin=dict(l=48, r=28, t=38, b=46), height=height, colorway=COLORS,
        legend=dict(orientation="h", y=1.1, yanchor="bottom", x=0,
                    title_text="", font=dict(size=11, color="#2B3B52")),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor="#C2B5A0", font_color="#0F1D36"),
        coloraxis_colorbar=dict(tickfont=dict(color="#2B3B52", size=11),
                                title=dict(font=dict(color="#0F1D36", size=11))),
    )
    axis = dict(gridcolor="#EFE9DF", zerolinecolor="#D6CBB9", tickcolor="#C2B5A0",
                automargin=True, title_font=dict(color="#2B3B52"), tickfont=dict(size=13, color="#475569"))
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    with st.container(border=True, key=f"chart-{key}" if key is not None else None):
        return st.plotly_chart(fig, on_select=on_select, selection_mode="points", width="stretch", theme=None, key=key,
                        config={"displaylogo": False, "scrollZoom": False})


def export(frame, filename):
    st.download_button("Download CSV", frame.to_csv(index=False).encode("utf-8"),
                       file_name=f"{filename}.csv", mime="text/csv", key=f"export-{filename}")


def grid(frame, count=300):
    st.dataframe(frame.head(count), width="stretch", hide_index=True)


def context(model):
    scope = table("predictions/test_context.parquet",
                  columns=["window_id", "harp", "issue", "start", "prediction_end"])
    scores = table("predictions/test_scores.parquet", filters=[("model", "==", model)])
    return scope.merge(scores, on="window_id", validate="one_to_one").sort_values("issue")


def case_picker(model):
    history = context(model)
    left, right = st.columns(2)
    harp = left.selectbox("Active region (HARP)", sorted(history.harp.unique()), key="predict-harp")
    region = history[history.harp == harp].reset_index(drop=True)
    stamps = region.issue.tolist()
    if len(stamps) == 1:
        st.caption(f"Forecast issue time · {stamps[0]} UTC")
        return region, 0
    cursor = right.selectbox("Forecast issue time (UTC)", list(range(len(stamps))),
                          format_func=lambda pos: str(stamps[pos]), key=f"predict-{harp}")
    return region, cursor


def current_window(window_id, p=5):
    frame = read(DATA / "processed" / f"windows_{p}.parquet", filters=[("window_id", "==", int(window_id))])
    if len(frame) != 1:
        st.error("The requested observation window could not be located.")
        st.stop()
    return frame


def trace(window_id, p=5):
    return read(DATA / "processed" / f"traces_{p}.parquet",
                filters=[("window_id", "==", int(window_id))]).sort_values("timestamp")


def case_summary(window, model, outcome_key, score_delta=None):
    from src.prediction import predict_historical

    reg = registry()
    entry = reg["models"][model]
    artifact = model_file(entry["file"])
    pattern_model = model_file("patterns.joblib") if artifact["variant"] >= 1 else None
    regimes = model_file("regimes.joblib") if artifact["variant"] >= 2 else None
    with threadpool_limits(limits=4):
        scores, flags = predict_historical(window, artifact, pattern_model, regimes)
    if score_delta is not None and abs(scores[0] - score_delta) > 1e-6:
        st.error("Frozen inference disagrees with the saved case score.")
        st.stop()
    call = "raised an alert" if flags[0] else "issued no alert"
    st.markdown(f"**The model {call}.** {entry['score_kind'].capitalize()} {scores[0]:.5g} · "
                f"validation TSS threshold {entry['threshold']:.5g}")
    if st.button("Reveal what happened", key=outcome_key):
        st.session_state.stage = 2
    if st.session_state.stage == 2:
        row = window.iloc[0]
        result = "A major flare followed" if row.target else "No major flare followed"
        st.info(f"The model {call}. {result} within 24 hours. Recorded label · {row.magnitude}")
        return True
    return False


def diagnostics(window):
    from src.patterns import pattern_features
    from src.regimes import regime_features

    with threadpool_limits(limits=4):
        membership = regime_features(window, model_file("regimes.joblib")).iloc[0]
        matches = pattern_features(window, model_file("patterns.joblib")).iloc[0]
    names = table("rules/model_patterns.csv")
    cols = st.columns(3)
    regimes = membership.filter(regex=r"^regime_\d+$")
    cols[0].metric("K-Means regime", regimes.idxmax().split("_")[-1])
    cols[1].metric("Isolation score", f"{membership.isolation_score:.3f}")
    cols[2].metric("LOF score", f"{membership.lof_score:.3f}")
    st.caption("The regime and novelty scores are discovery diagnostics. Higher novelty scores indicate less typical magnetic configurations.")
    triggered = names[names.feature.isin(matches[matches == 1].index)]
    if triggered.empty:
        st.info("This window triggered none of the frozen pattern indicators.")
    else:
        grid(triggered.rename(columns={"feature": "Indicator", "signature": "Historical magnetic signature"}))
    with st.expander("Magnetic window summaries"):
        pretty = pd.DataFrame({
            "Parameter": PARAMETERS,
            "Mean": [window.iloc[0][f"{p}__mean"] for p in PARAMETERS],
            "Trend per hour": [window.iloc[0][f"{p}__slope"] for p in PARAMETERS],
            "Last trusted observation": [window.iloc[0][f"{p}__last"] for p in PARAMETERS],
        })
        grid(pretty)


def weighted_rate(counts, rates):
    return (counts * rates).sum() / counts.sum()


def evidence(rows):
    """Compact, directly labelled comparisons with a shared zero and scale."""
    peak = max(value for _, value in rows) or 1
    bars = "".join(
        f'<div><span>{escape(label)}</span><strong>{value:.2%}</strong></div>'
        f'<div class="track"><i style="width:{100 * value / peak:.5f}%"></i></div>'
        for label, value in rows)
    st.html(f'<div class="evidence">{bars}</div>')


def rarity(stats):
    n, k = int(stats.windows.sum()), int(stats.positive.sum())
    st.html(f"""<div class="evidence rarity">
        <div><strong>Major flares followed about 1 in {round(n/k)} windows</strong></div>
        <div class="track"><i style="width:{100*k/n}%"></i></div>
        <span>Orange · {k:,} of {n:,} windows ({k/n:.2%}) carried an M/X label.</span>
        </div>""")



def describe(code):
    name, _, summary = code.partition("__")
    dictionary = table("tables/data_dictionary.csv").set_index("column")
    label = dictionary.definition.get(name, name)
    stat = {"max_step": "largest step", "max": "maximum", "min": "minimum",
            "std": "standard deviation"}.get(summary, summary.replace("_", " "))
    return f"{label} · {stat}" if stat else label


def rule_sentence(antecedent):
    subjects = {
        "ABSNJZH__range": "The swing in net current helicity magnitude",
        "MEANJZD__volatility": "The variation in vertical current density",
        "R_VALUE__max": "Peak flux near strong magnetic polarity boundaries",
        "R_VALUE__min": "Minimum flux near strong magnetic polarity boundaries",
    }
    parts = []
    for term in antecedent.split(" + "):
        code, state = term.split("=")
        parts.append(f"{subjects.get(code, code)} was {state.lower()}.")
    return " ".join(parts)


def select_point(chart_key, widget_key, options):
    points = st.session_state[chart_key]["selection"]["points"]
    if points:
        identity = points[-1]["customdata"][0]
        if identity in options:
            st.session_state[widget_key] = identity


def point_callback(key, widget, options):
    from functools import partial
    return partial(select_point, key, widget, options)


def tradeoff():
    scores = table("metrics/ablation.csv")
    test = scores[scores.split.eq("Test")].sort_values("model")
    a, c = test.iloc[0], test.iloc[-1]
    interval = table("metrics/ablation_harp_intervals.csv").set_index("contrast").loc["C − A"]
    return a, c, interval


def verdict():
    a, c, ci = tradeoff()
    qualifier = ("The interval includes zero, so a ranking gain remains uncertain."
                 if ci.lower_95 <= 0 <= ci.upper_95 else "The interval excludes zero.")
    return (f"Test average precision was {a.average_precision:.3f} for A and "
            f"{c.average_precision:.3f} for C. At the HSS thresholds, correct alerts went from "
            f"{a.precision_at_hss:.1%} to {c.precision_at_hss:.1%} of all alerts. "
            f"The paired 95% interval for the AP change was {ci.lower_95:+.3f} to {ci.upper_95:+.3f}. {qualifier}")
