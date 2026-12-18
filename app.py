"""HELIOS historical solar flare research application."""

import streamlit as st

from src.common import ROOT, config

st.set_page_config(page_title=config("app")["title"], page_icon="☀", layout="wide",
                   initial_sidebar_state="auto")
st.html("<style>" + (ROOT / "assets" / "styles.css").read_text(encoding="utf-8") + "</style>")
st.html("""<script>
  try {
    let reset = false;
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (k && k.startsWith("stActiveTheme")) {
        const v = localStorage.getItem(k) || "";
        if (v.includes('"Dark"') || v === "Dark") {
          localStorage.removeItem(k);
          reset = true;
        }
      }
    }
    if (reset && !sessionStorage.getItem("helios_light_reloaded")) {
      sessionStorage.setItem("helios_light_reloaded", "1");
      location.reload();
    }
  } catch (_) {}
</script>""", unsafe_allow_javascript=True)
st.logo(str(ROOT / "assets" / "helios-light.webp"), size="large",
        icon_image=str(ROOT / "assets" / "helios-symbol.webp"))

pages = {
    "Overview": [
        st.Page("views/mission.py", title="Mission Control", icon=":material/space_dashboard:", default=True),
    ],
    "KDD · Data & Features": [
        st.Page("views/data.py", title="Data Observatory", icon=":material/dataset:", url_path="data"),
        st.Page("views/features.py", title="Feature Intelligence", icon=":material/analytics:", url_path="features"),
    ],
    "KDD · Discovery": [
        st.Page("views/regimes.py", title="Magnetic Regime Explorer", icon=":material/scatter_plot:", url_path="regimes"),
        st.Page("views/patterns.py", title="Pattern Discovery", icon=":material/account_tree:", url_path="patterns"),
    ],
    "KDD · Evaluation": [
        st.Page("views/prediction.py", title="Flare Prediction", icon=":material/monitoring:", url_path="prediction"),
        st.Page("views/research.py", title="Research Findings", icon=":material/science:", url_path="research"),
    ],
}
st.navigation(pages, expanded=True).run()
