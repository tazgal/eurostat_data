import streamlit as st
import pandas as pd
import plotly.express as px
from utils import fetch_eurostat

st.title("📊 Δημοσιονομικά Μεγέθη")
st.caption("Βασικοί μακροοικονομικοί δείκτες από τη Eurostat")

GEO_OPTIONS = {
    "Ελλάδα": "EL", "Γερμανία": "DE", "Γαλλία": "FR",
    "Ιταλία": "IT", "Ισπανία": "ES", "Πορτογαλία": "PT",
    "Μέσος όρος ΕΕ": "EU27_2020",
}

def latest_value(df, col="value"):
    if df is None or df.empty:
        return None
    return df.sort_values("time")[col].iloc[-1]

def fetch_multi(dataset, geo_list, **kwargs):
    frames = []
    for label, code in geo_list.items():
        df = fetch_eurostat(dataset, geo=code, **kwargs)
        if not df.empty:
            df = df[["time", "value"]].copy()
            df["Χώρα"] = label
            frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

# Βοηθητική συνάρτηση για εμφάνιση πίνακα και λήψη CSV
def show_data_expander(df, filename, label="Πίνακας δεδομένων"):
    if df is not None and not df.empty:
        with st.expander(label, expanded=False):
            st.dataframe(df, use_container_width=True)
            csv = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "⬇️ Λήψη CSV",
                csv,
                file_name=filename,
                mime="text/csv",
                key=f"dl_{filename}",
            )

# ==================== TABS ====================
tab_overview, tab_gdp, tab_gov, tab_bop, tab_hicp, tab_irt = st.tabs([
    "📋 Επισκόπηση", "📈 Ανάπτυξη (ΑΕΠ)", "🏛️ Δημοσιονομικά",
    "🌍 Ισοζύγιο Πληρωμών", "💰 Τιμές (Πληθωρισμός)", "📉 Επιτόκια",
])

# ==================== TAB 0: ΕΠΙΣΚΟΠΗΣΗ ====================
with tab_overview:
    st.subheader("Συγκεντρωτικοί Δείκτες")
    st.caption("Επιλέξτε χώρα για να δείτε όλους τους βασικούς δείκτες συγκεντρωμένους")

    sel_overview = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="ov_geo")
    code_ov = GEO_OPTIONS[sel_overview]

    with st.spinner("Φόρτωση δεικτών…"):
        df_gdp_ov = fetch_eurostat(
            "namq_10_gdp", geo=code_ov, na_item="B1GQ",
            unit="CLV_PCH_SM", s_adj="SCA", sinceTimePeriod="2020-Q1",
        )
        gdp_val = latest_value(df_gdp_ov)

        df_def_ov = fetch_eurostat(
            "gov_10dd_edpt1", geo=code_ov, unit="PC_GDP",
            na_item="B9", sinceTimePeriod="2020",
        )
        def_val = latest_value(df_def_ov)

        df_debt_ov = fetch_eurostat(
            "gov_10dd_edpt1", geo=code_ov, unit="PC_GDP",
            na_item="GD", sector="S13", sinceTimePeriod="2020",
        )
        debt_val = latest_value(df_debt_ov)

        df_bop_ov = fetch_eurostat(
            "bop_gdp6_q", geo=code_ov,
            bop_item="CA", stk_flow="BAL", unit="PC_GDP",
            partner="WRL_REST", s_adj="NSA",
            sinceTimePeriod="2020-Q1",
        )
        bop_val = latest_value(df_bop_ov)

        df_hicp_ov = fetch_eurostat(
            "prc_hicp_minr", geo=code_ov,
            coicop18="TOTAL", unit="RCH_A",
            sinceTimePeriod="2023-01",
        )
        hicp_val = latest_value(df_hicp_ov)

        df_irt_ov = fetch_eurostat(
            "irt_lt_mcby_m", geo=code_ov,
            sinceTimePeriod="2023-01",
        )
        irt_val = latest_value(df_irt_ov)

    c1, c2, c3 = st.columns(3)
    c1.metric("Ανάπτυξη ΑΕΠ (τριμ. %)", f"{gdp_val:.1f}%" if gdp_val else "—")
    c2.metric("Έλλειμμα (% ΑΕΠ)", f"{def_val:.1f}%" if def_val else "—", delta_color="inverse")
    c3.metric("Χρέος (% ΑΕΠ)", f"{debt_val:.1f}%" if debt_val else "—")

    c4, c5, c6 = st.columns(3)
    c4.metric("Ισοζύγιο τρεχ. συναλ. (% ΑΕΠ)", f"{bop_val:.1f}%" if bop_val else "—")
    c5.metric("Πληθωρισμός (ΕνΔΤΚ %)", f"{hicp_val:.1f}%" if hicp_val else "—", delta_color="inverse")
    c6.metric("Μακροπρόθεσμο επιτόκιο", f"{irt_val:.2f}%" if irt_val else "—")

    st.caption("Οι τιμές είναι οι πιο πρόσφατες διαθέσιμες. Το «—» σημαίνει ότι δεν βρέθηκαν δεδομένα.")

# ==================== TAB 1: ΑΕΠ ====================
with tab_gdp:
    st.subheader("Ανάπτυξη & Μέγεθος Οικονομίας")
    st.caption("Το ΑΕΠ μετρά τη συνολική αξία αγαθών και υπηρεσιών που παράγει μια οικονομία. Ο ρυθμός ανάπτυξης δείχνει πόσο γρήγορα μεγαλώνει ή συρρικνώνεται.")

    st.link_button("🔗 Dataset: namq_10_gdp", "https://ec.europa.eu/eurostat/databrowser/view/namq_10_gdp/default/table")

    col_g1, col_g2 = st.columns(2)
    with col_g1:
        sel_gdp = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="gdp_geo")
        code_gdp = GEO_OPTIONS[sel_gdp]
    with col_g2:
        gdp_unit = st.selectbox("Μέτρο", ["Ετήσια % μεταβολή", "Τριμηνιαία % μεταβολή"], key="gdp_unit")
        unit_map_gdp = {"Ετήσια % μεταβολή": "CLV_PCH_SM", "Τριμηνιαία % μεταβολή": "CLV_PCH_PRE"}
        unit_gdp = unit_map_gdp[gdp_unit]

    with st.spinner("Φόρτωση…"):
        df_gdp = fetch_eurostat(
            "namq_10_gdp", geo=code_gdp, na_item="B1GQ",
            unit=unit_gdp, s_adj="SCA", sinceTimePeriod="2015-Q1",
        )

    if df_gdp.empty:
        st.warning("Δεν βρέθηκαν δεδομένα.")
    else:
        df_gdp = df_gdp[["time", "value"]].rename(columns={"value": "Τιμή (%)"}).sort_values("time")
        years_gdp = df_gdp["time"].str[:4].astype(int)
        yr_gdp = st.slider("Εύρος ετών", int(years_gdp.min()), int(years_gdp.max()),
                           (int(years_gdp.min()), int(years_gdp.max())), key="gdp_years")
        df_gdp_f = df_gdp[years_gdp.between(*yr_gdp)]

        fig_gdp = px.line(df_gdp_f, x="time", y="Τιμή (%)",
                          title=f"ΑΕΠ — {sel_gdp} ({gdp_unit})", markers=True)
        fig_gdp.update_layout(xaxis_title="Τρίμηνο", yaxis_title="%", hovermode="x unified")
        st.plotly_chart(fig_gdp, use_container_width=True)
        show_data_expander(df_gdp_f, f"gdp_{code_gdp}.csv")

    st.divider()
    st.markdown("### 🔍 Σύγκριση χωρών")
    cmp_gdp = st.multiselect("Χώρες", list(GEO_OPTIONS.keys()),
                             default=["Ελλάδα", "Μέσος όρος ΕΕ"], key="gdp_cmp")
    if cmp_gdp:
        df_all_gdp = fetch_multi("namq_10_gdp", {k: GEO_OPTIONS[k] for k in cmp_gdp},
                                 na_item="B1GQ", unit=unit_gdp, s_adj="SCA", sinceTimePeriod="2015-Q1")
        if not df_all_gdp.empty:
            fig_cmp_gdp = px.line(df_all_gdp, x="time", y="value", color="Χώρα", markers=True,
                                  title=f"ΑΕΠ — Σύγκριση ({gdp_unit})")
            fig_cmp_gdp.update_layout(xaxis_title="Τρίμηνο", yaxis_title="%", hovermode="x unified")
            st.plotly_chart(fig_cmp_gdp, use_container_width=True)
            show_data_expander(df_all_gdp, "gdp_comparison.csv")

# ==================== TAB 2: ΔΗΜΟΣΙΟΝΟΜΙΚΑ ====================
with tab_gov:
    st.subheader("Δημόσια Οικονομικά")
    st.caption("Το έλλειμμα/πλεόνασμα δείχνει αν το κράτος ξοδεύει περισσότερα από όσα εισπράττει. Το χρέος είναι το συνολικό ποσό που οφείλει η γενική κυβέρνηση. Και τα δύο εκφράζονται ως % του ΑΕΠ.")

    st.link_button("🔗 Dataset: gov_10dd_edpt1", "https://ec.europa.eu/eurostat/databrowser/view/gov_10dd_edpt1/default/table")

    sel_gov = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="gov_geo")
    code_gov = GEO_OPTIONS[sel_gov]

    with st.spinner("Φόρτωση…"):
        df_def = fetch_eurostat("gov_10dd_edpt1", geo=code_gov, unit="PC_GDP",
                                na_item="B9", sinceTimePeriod="2010")
        df_debt = fetch_eurostat("gov_10dd_edpt1", geo=code_gov, unit="PC_GDP",
                                 na_item="GD", sinceTimePeriod="2010")

    col1, col2 = st.columns(2)
    
    with col1:
        if not df_def.empty:
            d_def = (
                df_def[["time", "value"]]
                .rename(columns={"value": "Έλλειμμα/Πλεόνασμα (% ΑΕΠ)"})
                .sort_values("time")
                .groupby("time", as_index=False)
                .last()
            )
            d_def["Κατάσταση"] = d_def["Έλλειμμα/Πλεόνασμα (% ΑΕΠ)"].apply(
                lambda x: "Πλεόνασμα" if x >= 0 else "Έλλειμμα"
            )
            fig_def = px.bar(
                d_def, x="time", y="Έλλειμμα/Πλεόνασμα (% ΑΕΠ)",
                color="Κατάσταση",
                color_discrete_map={"Πλεόνασμα": "green", "Έλλειμμα": "red"},
                title=f"Έλλειμμα/Πλεόνασμα — {sel_gov}",
            )
            fig_def.update_layout(xaxis_title="Έτος", yaxis_title="% ΑΕΠ", showlegend=False)
            st.plotly_chart(fig_def, use_container_width=True)
            show_data_expander(d_def, f"deficit_{code_gov}.csv")
        else:
            st.warning("Δεν βρέθηκαν δεδομένα ελλείμματος.")

    with col2:
        if not df_debt.empty:
            d_debt = (
                df_debt[["time", "value"]]
                .rename(columns={"value": "Χρέος (% ΑΕΠ)"})
                .sort_values("time")
                .groupby("time", as_index=False)
                .last()
            )
            fig_debt = px.bar(
                d_debt, x="time", y="Χρέος (% ΑΕΠ)",
                title=f"Χρέος — {sel_gov}",
                color="Χρέος (% ΑΕΠ)", color_continuous_scale="Reds",
            )
            fig_debt.update_layout(xaxis_title="Έτος", yaxis_title="% ΑΕΠ", showlegend=False)
            st.plotly_chart(fig_debt, use_container_width=True)
            show_data_expander(d_debt, f"debt_{code_gov}.csv")
        else:
            st.warning("Δεν βρέθηκαν δεδομένα χρέους.")

    st.divider()
    st.markdown("### 🔍 Σύγκριση χωρών")

    gov_indicator = st.radio("Δείκτης σύγκρισης", ["Έλλειμμα/Πλεόνασμα", "Χρέος"],
                             horizontal=True, key="gov_cmp_indicator")
    gov_na_cmp = "B9" if gov_indicator == "Έλλειμμα/Πλεόνασμα" else "GD"

    cmp_gov = st.multiselect("Χώρες", list(GEO_OPTIONS.keys()),
                             default=["Ελλάδα", "Μέσος όρος ΕΕ"], key="gov_cmp")
    
    if cmp_gov:
        df_all_gov = fetch_multi("gov_10dd_edpt1", {k: GEO_OPTIONS[k] for k in cmp_gov},
                                 unit="PC_GDP", na_item=gov_na_cmp, sinceTimePeriod="2010")
        
        if not df_all_gov.empty:
            df_all_gov_clean = (
                df_all_gov
                .sort_values("time")
                .groupby(["time", "Χώρα"], as_index=False)
                .last()
            )

            fig_cmp_gov = px.line(
                df_all_gov_clean, x="time", y="value", color="Χώρα", markers=True,
                title=f"{gov_indicator} — Σύγκριση (% ΑΕΠ)",
            )
            fig_cmp_gov.update_layout(xaxis_title="Έτος", yaxis_title="% ΑΕΠ", hovermode="x unified")
            st.plotly_chart(fig_cmp_gov, use_container_width=True)
            show_data_expander(df_all_gov_clean, "gov_comparison.csv")
        else:
            st.warning("Δεν βρέθηκαν δεδομένα για τις επιλεγμένες χώρες.")

# ==================== TAB 3: ΙΣΟΖΥΓΙΟ ΠΛΗΡΩΜΩΝ ====================
with tab_bop:
    st.subheader("Ισοζύγιο Τρεχουσών Συναλλαγών")
    st.caption("Δείχνει αν μια χώρα είναι καθαρός εξαγωγέας (πλεόνασμα) ή εισαγωγέας (έλλειμμα) κεφαλαίων. Θετικό = εισροή κεφαλαίων, αρνητικό = εκροή.")

    st.link_button("🔗 Dataset: bop_gdp6_q", "https://ec.europa.eu/eurostat/databrowser/view/bop_gdp6_q/default/table")

    sel_bop = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="bop_geo")
    code_bop = GEO_OPTIONS[sel_bop]

    with st.spinner("Φόρτωση…"):
        df_bop = fetch_eurostat(
            "bop_gdp6_q", geo=code_bop,
            bop_item="CA", stk_flow="BAL", unit="PC_GDP",
            partner="WRL_REST", s_adj="NSA",
            sinceTimePeriod="2010-Q1",
        )

    if df_bop.empty:
        st.warning("Δεν βρέθηκαν δεδομένα.")
    else:
        df_bop = df_bop[["time", "value"]].rename(columns={"value": "% ΑΕΠ"}).sort_values("time")
        fig_bop = px.bar(df_bop, x="time", y="% ΑΕΠ", title=f"Ισοζύγιο τρεχ. συναλ. — {sel_bop}")
        fig_bop.update_layout(xaxis_title="Τρίμηνο", yaxis_title="% ΑΕΠ")
        st.plotly_chart(fig_bop, use_container_width=True)
        show_data_expander(df_bop, f"bop_{code_bop}.csv")

    st.divider()
    st.markdown("### 🔍 Σύγκριση χωρών")
    cmp_bop = st.multiselect("Χώρες", list(GEO_OPTIONS.keys()),
                             default=["Ελλάδα", "Μέσος όρος ΕΕ"], key="bop_cmp")
    if cmp_bop:
        df_all_bop = fetch_multi(
            "bop_gdp6_q", {k: GEO_OPTIONS[k] for k in cmp_bop},
            bop_item="CA", stk_flow="BAL", unit="PC_GDP",
            partner="WRL_REST", s_adj="NSA",
            sinceTimePeriod="2010-Q1",
        )
        if not df_all_bop.empty:
            fig_cmp_bop = px.line(df_all_bop, x="time", y="value", color="Χώρα", markers=True,
                                  title="Ισοζύγιο τρεχ. συναλ. — Σύγκριση (% ΑΕΠ)")
            fig_cmp_bop.update_layout(xaxis_title="Τρίμηνο", yaxis_title="% ΑΕΠ", hovermode="x unified")
            st.plotly_chart(fig_cmp_bop, use_container_width=True)
            show_data_expander(df_all_bop, "bop_comparison.csv")

# ==================== TAB 4: ΤΙΜΕΣ ====================
with tab_hicp:
    st.subheader("Τιμές & Πληθωρισμός")
    st.caption("Ο ΕνΔΤΚ μετρά τις μεταβολές των τιμών αγαθών και υπηρεσιών που καταναλώνουν τα νοικοκυριά. Ο ετήσιος ρυθμός είναι ο πληθωρισμός.")

    st.link_button("🔗 Dataset: prc_hicp_minr", "https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_minr/default/table")

    sel_hicp = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="hicp_geo")
    code_hicp = GEO_OPTIONS[sel_hicp]

    with st.spinner("Φόρτωση…"):
        df_hicp = fetch_eurostat(
            "prc_hicp_minr", geo=code_hicp,
            coicop18="TOTAL", unit="RCH_A",
            sinceTimePeriod="2015-01",
        )

    if df_hicp.empty:
        st.warning("Δεν βρέθηκαν δεδομένα.")
    else:
        df_hicp = df_hicp[["time", "value"]].rename(columns={"value": "Πληθωρισμός (%)"}).sort_values("time")
        fig_hicp = px.line(df_hicp, x="time", y="Πληθωρισμός (%)",
                           title=f"Πληθωρισμός (ΕνΔΤΚ) — {sel_hicp}", markers=True)
        fig_hicp.update_layout(xaxis_title="Μήνας", yaxis_title="%", hovermode="x unified")
        st.plotly_chart(fig_hicp, use_container_width=True)
        show_data_expander(df_hicp, f"hicp_{code_hicp}.csv")

    st.divider()
    st.markdown("### 🔍 Σύγκριση χωρών")
    cmp_hicp = st.multiselect("Χώρες", list(GEO_OPTIONS.keys()),
                              default=["Ελλάδα", "Μέσος όρος ΕΕ"], key="hicp_cmp")
    if cmp_hicp:
        df_all_hicp = fetch_multi(
            "prc_hicp_minr", {k: GEO_OPTIONS[k] for k in cmp_hicp},
            coicop18="TOTAL", unit="RCH_A",
            sinceTimePeriod="2015-01",
        )
        if not df_all_hicp.empty:
            fig_cmp_hicp = px.line(df_all_hicp, x="time", y="value", color="Χώρα", markers=True,
                                   title="Πληθωρισμός — Σύγκριση")
            fig_cmp_hicp.update_layout(xaxis_title="Μήνας", yaxis_title="%", hovermode="x unified")
            st.plotly_chart(fig_cmp_hicp, use_container_width=True)
            show_data_expander(df_all_hicp, "hicp_comparison.csv")

# ==================== TAB 5: ΕΠΙΤΟΚΙΑ ====================
with tab_irt:
    st.subheader("Μακροπρόθεσμα Επιτόκια")
    st.caption("Η απόδοση του 10ετούς κρατικού ομολόγου δείχνει το κόστος δανεισμού του κράτους και την εμπιστοσύνη της αγοράς. Υψηλότερο = μεγαλύτερο ρίσκο.")

    st.link_button("🔗 Dataset: irt_lt_mcby_m", "https://ec.europa.eu/eurostat/databrowser/view/irt_lt_mcby_m/default/table")

    sel_irt = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="irt_geo")
    code_irt = GEO_OPTIONS[sel_irt]

    with st.spinner("Φόρτωση…"):
        df_irt = fetch_eurostat("irt_lt_mcby_m", geo=code_irt, sinceTimePeriod="2015-01")

    if df_irt.empty:
        st.warning("Δεν βρέθηκαν δεδομένα.")
    else:
        df_irt = df_irt[["time", "value"]].rename(columns={"value": "Επιτόκιο (%)"}).sort_values("time")
        fig_irt = px.line(df_irt, x="time", y="Επιτόκιο (%)",
                          title=f"10ετές κρατικό ομόλογο — {sel_irt}", markers=True)
        fig_irt.update_layout(xaxis_title="Μήνας", yaxis_title="%", hovermode="x unified")
        st.plotly_chart(fig_irt, use_container_width=True)
        show_data_expander(df_irt, f"irt_{code_irt}.csv")

    st.divider()
    st.markdown("### 🔍 Σύγκριση χωρών")
    cmp_irt = st.multiselect("Χώρες", list(GEO_OPTIONS.keys()),
                             default=["Ελλάδα", "Μέσος όρος ΕΕ"], key="irt_cmp")
    if cmp_irt:
        df_all_irt = fetch_multi("irt_lt_mcby_m", {k: GEO_OPTIONS[k] for k in cmp_irt},
                                 sinceTimePeriod="2015-01")
        if not df_all_irt.empty:
            fig_cmp_irt = px.line(df_all_irt, x="time", y="value", color="Χώρα", markers=True,
                                  title="Μακροπρόθεσμα επιτόκια — Σύγκριση")
            fig_cmp_irt.update_layout(xaxis_title="Μήνας", yaxis_title="%", hovermode="x unified")
            st.plotly_chart(fig_cmp_irt, use_container_width=True)
            show_data_expander(df_all_irt, "irt_comparison.csv")
