"""Experimental findings, project provenance and reproducibility."""

import streamlit as st

from src.common import config
from views.story import featured, findings
from views.shared import tradeoff, rule_sentence, RESULTS, export, grid, logo, report, table, title


def render():
    main, mark = st.columns([3, 1], vertical_alignment="center")
    with main:
        title("Research Findings", "What did HELIOS actually learn?")
    with mark:
        logo(170)
    summary, method, verification, references = st.tabs(
        ["Experimental findings", "Study design", "Technical verification", "References and contributors"],
        key="research-tab", on_change="rerun",
    )
    if summary.open:
        with summary:
            rule = featured()
            st.subheader("A magnetic pattern flagged higher risk")
            st.write(rule_sentence(rule.antecedent))
            findings(rule)
            _, _, interval = tradeoff()
            st.subheader("Would these signals help on a new solar cycle?")
            st.write(f"The ranking change could range from **{interval.lower_95:+.3f} to {interval.upper_95:+.3f}** "
                     "in the paired 95% interval. The pattern is an association. We need later observations to test whether it holds.")
            with st.expander("Read the full findings"):
                report("EXPERIMENTAL_FINDINGS")
    if method.open:
        with method:
            report("METHODOLOGY")
    if verification.open:
        with verification:
            choices = {"Syllabus coverage": "SYLLABUS_COMPLIANCE", "Temporal leakage": "LEAKAGE_VALIDATION",
                       "Model and mining verification": "EXPERIMENT_VERIFICATION", "Final audit": "FINAL_TECHNICAL_AUDIT"}
            view = st.selectbox("Verification report", choices)
            if view == "Syllabus coverage" and (RESULTS / "tables" / "implementation_audit.csv").is_file():
                matrix = table("tables/implementation_audit.csv")
                groups = st.multiselect("Algorithm group", sorted(matrix.group.unique()))
                if groups:
                    matrix = matrix[matrix.group.isin(groups)]
                grid(matrix[["technique", "status", "application", "execution_evidence", "limitation"]])
                export(matrix, "helios-implementation-audit")
            else:
                report(choices[view])
    if references.open:
        with references:
            st.subheader("Contributors")
            contributors = config("app").get("contributors", [])
            if contributors:
                st.table(contributors)
            report("REFERENCES")


if __name__ == "__main__":
    render()
