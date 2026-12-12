import streamlit as st
import pandas as pd
import plotly.express as px
from utils import fetch_eurostat

st.title("📊 Επισκόπηση Εθνικών Οικονομιών")
st.caption("Βασικοί μακροοικονομικοί δείκτες από τη Eurostat")

# Κοινές επιλογές χωρών
GEO_OPTIONS = {
    "Ελλάδα": "EL", "Γερμανία": "DE", "Γαλλία": "FR",
    "Ιταλία": "IT", "Ισπανία": "ES", "Πορτογαλία": "PT",
    "Μέσος όρος ΕΕ": "EU27_2020",
}

# Βοηθητική συνάρτηση: ασφαλής εξαγωγή τελευταίας τιμής
def latest_value(df, col="value"):
    if df is None or df.empty:
        return None
    return df.sort_values("time")[col].iloc[-1]

# Βοηθητική συνάρτηση: ανάκτηση δεδομένων για πολλές χώρες
def fetch_multi(dataset, geo_list, **kwargs):
    frames = []
    for label, code in geo_list.items():
        df = fetch_eurostat(dataset, geo=code, **kwargs)
        if not df.empty:
            df = df[["time", "value"]].copy()
            df["Χώρα"] = label
            frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

# ==================== ΔΗΛΩΣΗ TABS ====================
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
        # 1. Ρυθμός ανάπτυξης ΑΕΠ (τριμηνιαίος, ετήσια % μεταβολή)
        df_gdp_ov = fetch_eurostat(
            "namq_10_gdp", geo=code_ov, na_item="B1GQ",
            unit="CLV_PCH_SM", s_adj="SCA", sinceTimePeriod="2020-Q1",
        )
        gdp_val = latest_value(df_gdp_ov)

        # 2. Έλλειμμα/Πλεόνασμα (% ΑΕΠ)
        df_def_ov = fetch_eurostat(
            "gov_10dd_edpt1", geo=code_ov, unit="PC_GDP",
            na_item="B9", sinceTimePeriod="2020",
        )
        def_val = latest_value(df_def_ov)

        # 3. Χρέος (% ΑΕΠ)
        df_debt_ov = fetch_eurostat(
            "gov_10dd_edpt1", geo=code_ov, unit="PC_GDP",
            na_item="GD", sinceTimePeriod="2020",
        )
        debt_val = latest_value(df_debt_ov)

        # 4. Ισοζύγιο τρεχουσών συναλλαγών (% ΑΕΠ) — ΔΙΟΡΘΩΣΗ: bop_gdp6_q + partner
        df_bop_ov = fetch_eurostat(
            "bop_gdp6_q", geo=code_ov,
            bop_item="CA", stk_flow="BAL", unit="PC_GDP",
            partner="WRL_REST",
            sinceTimePeriod="2020-Q1",
        )
        bop_val = latest_value(df_bop_ov)

        # 5. Πληθωρισμός (ΕνΔΤΚ, ετήσιος %)
        df_hicp_ov = fetch_eurostat(
            "prc_hicp_manr", geo=code_ov, coicop="CP00",
            sinceTimePeriod="2023-01",
        )
        hicp_val = latest_value(df_hicp_ov)

        # 6. Μακροπρόθεσμο επιτόκιο
        df_irt_ov = fetch_eurostat(
            "irt_lt_mcby", geo=code_ov,
            sinceTimePeriod="2023-01",
        )
        irt_val = latest_value(df_irt_ov)

    # Εμφάνιση metrics σε 3x2 διάταξη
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

# ==================== TAB 2: ΔΗΜΟΣΙΟΝΟΜΙΚΑ ====================
with tab_gov:
    st.subheader("Δημόσια Οικονομικά")
    st.caption("Το έλλειμμα/πλεόνασμα δείχνει αν το κράτος ξοδεύει περισσότερα από όσα εισπράττει. Το χρέος είναι το συνολικό ποσό που οφείλει η γενική κυβέρνηση. Και τα δύο εκφράζονται ως % του ΑΕΠ.")

    st.link_button("🔗 Dataset: gov_10dd_edpt1", "https://ec.europa.eu/eurostat/databrowser/view/gov_10dd_edpt1/default/table")

    col_go1, col_go2 = st.columns(2)
    with col_go1:
        sel_gov = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="gov_geo")
        code_gov = GEO_OPTIONS[sel_gov]
    with col_go2:
        gov_item = st.selectbox("Δείκτης", ["Έλλειμμα/Πλεόνασμα", "Χρέος"], key="gov_item")
        gov_na = "B9" if gov_item == "Έλλειμμα/Πλεόνασμα" else "GD"

    with st.spinner("Φόρτωση…"):
        df_gov = fetch_eurostat("gov_10dd_edpt1", geo=code_gov, unit="PC_GDP",
                                na_item=gov_na, sinceTimePeriod="2010")

    if df_gov.empty:
        st.warning("Δεν βρέθηκαν δεδομένα.")
    else:
        df_gov = df_gov[["time", "value"]].rename(columns={"value": "% ΑΕΠ"}).sort_values("time")
        fig_gov = px.bar(df_gov, x="time", y="% ΑΕΠ", title=f"{gov_item} — {sel_gov}")
        fig_gov.update_layout(xaxis_title="Έτος", yaxis_title="% ΑΕΠ")
        st.plotly_chart(fig_gov, use_container_width=True)

    st.divider()
    st.markdown("### 🔍 Σύγκριση χωρών")
    cmp_gov = st.multiselect("Χώρες", list(GEO_OPTIONS.keys()),
                             default=["Ελλάδα", "Μέσος όρος ΕΕ"], key="gov_cmp")
    if cmp_gov:
        df_all_gov = fetch_multi("gov_10dd_edpt1", {k: GEO_OPTIONS[k] for k in cmp_gov},
                                 unit="PC_GDP", na_item=gov_na, sinceTimePeriod="2010")
        if not df_all_gov.empty:
            fig_cmp_gov = px.line(df_all_gov, x="time", y="value", color="Χώρα", markers=True,
                                  title=f"{gov_item} — Σύγκριση (% ΑΕΠ)")
            fig_cmp_gov.update_layout(xaxis_title="Έτος", yaxis_title="% ΑΕΠ", hovermode="x unified")
            st.plotly_chart(fig_cmp_gov, use_container_width=True)

# ==================== TAB 3: ΙΣΟΖΥΓΙΟ ΠΛΗΡΩΜΩΝ ====================
with tab_bop:
    st.subheader("Ισοζύγιο Τρεχουσών Συναλλαγών")
    st.caption("Δείχνει αν μια χώρα είναι καθαρός εξαγωγέας (πλεόνασμα) ή εισαγωγέας (έλλειμμα) κεφαλαίων. Θετικό = εισροή κεφαλαίων, αρνητικό = εκροή.")

    st.link_button("🔗 Dataset: bop_gdp6_q", "https://ec.europa.eu/eurostat/databrowser/view/bop_gdp6_q/default/table")

    sel_bop = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="bop_geo")
    code_bop = GEO_OPTIONS[sel_bop]

    with st.spinner("Φόρτωση…"):
        # ΔΙΟΡΘΩΣΗ: bop_gdp6_q + partner="WRL_REST"
        df_bop = fetch_eurostat(
            "bop_gdp6_q", geo=code_bop,
            bop_item="CA", stk_flow="BAL", unit="PC_GDP",
            partner="WRL_REST",
            sinceTimePeriod="2010-Q1",
        )

    if df_bop.empty:
        st.warning("Δεν βρέθηκαν δεδομένα.")
    else:
        df_bop = df_bop[["time", "value"]].rename(columns={"value": "% ΑΕΠ"}).sort_values("time")
        fig_bop = px.bar(df_bop, x="time", y="% ΑΕΠ", title=f"Ισοζύγιο τρεχ. συναλ. — {sel_bop}")
        fig_bop.update_layout(xaxis_title="Τρίμηνο", yaxis_title="% ΑΕΠ")
        st.plotly_chart(fig_bop, use_container_width=True)

    st.divider()
    st.markdown("### 🔍 Σύγκριση χωρών")
    cmp_bop = st.multiselect("Χώρες", list(GEO_OPTIONS.keys()),
                             default=["Ελλάδα", "Μέσος όρος ΕΕ"], key="bop_cmp")
    if cmp_bop:
        # ΔΙΟΡΘΩΣΗ: bop_gdp6_q + partner="WRL_REST"
        df_all_bop = fetch_multi(
            "bop_gdp6_q", {k: GEO_OPTIONS[k] for k in cmp_bop},
            bop_item="CA", stk_flow="BAL", unit="PC_GDP",
            partner="WRL_REST",
            sinceTimePeriod="2010-Q1",
        )
        if not df_all_bop.empty:
            fig_cmp_bop = px.line(df_all_bop, x="time", y="value", color="Χώρα", markers=True,
                                  title="Ισοζύγιο τρεχ. συναλ. — Σύγκριση (% ΑΕΠ)")
            fig_cmp_bop.update_layout(xaxis_title="Τρίμηνο", yaxis_title="% ΑΕΠ", hovermode="x unified")
            st.plotly_chart(fig_cmp_bop, use_container_width=True)

# ==================== TAB 4: ΤΙΜΕΣ ====================
with tab_hicp:
    st.subheader("Τιμές & Πληθωρισμός")
    st.caption("Ο ΕνΔΤΚ μετρά τις μεταβολές των τιμών αγαθών και υπηρεσιών που καταναλώνουν τα νοικοκυριά. Ο ετήσιος ρυθμός είναι ο πληθωρισμός.")

    st.link_button("🔗 Dataset: prc_hicp_manr", "https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_manr/default/table")

    sel_hicp = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="hicp_geo")
    code_hicp = GEO_OPTIONS[sel_hicp]

    with st.spinner("Φόρτωση…"):
        df_hicp = fetch_eurostat("prc_hicp_manr", geo=code_hicp, coicop="CP00",
                                 sinceTimePeriod="2015-01")

    if df_hicp.empty:
        st.warning("Δεν βρέθηκαν δεδομένα.")
    else:
        df_hicp = df_hicp[["time", "value"]].rename(columns={"value": "Πληθωρισμός (%)"}).sort_values("time")
        fig_hicp = px.line(df_hicp, x="time", y="Πληθωρισμός (%)",
                           title=f"Πληθωρισμός (ΕνΔΤΚ) — {sel_hicp}", markers=True)
        fig_hicp.update_layout(xaxis_title="Μήνας", yaxis_title="%", hovermode="x unified")
        st.plotly_chart(fig_hicp, use_container_width=True)

    st.divider()
    st.markdown("### 🔍 Σύγκριση χωρών")
    cmp_hicp = st.multiselect("Χώρες", list(GEO_OPTIONS.keys()),
                              default=["Ελλάδα", "Μέσος όρος ΕΕ"], key="hicp_cmp")
    if cmp_hicp:
        df_all_hicp = fetch_multi("prc_hicp_manr", {k: GEO_OPTIONS[k] for k in cmp_hicp},
                                  coicop="CP00", sinceTimePeriod="2015-01")
        if not df_all_hicp.empty:
            fig_cmp_hicp = px.line(df_all_hicp, x="time", y="value", color="Χώρα", markers=True,
                                   title="Πληθωρισμός — Σύγκριση")
            fig_cmp_hicp.update_layout(xaxis_title="Μήνας", yaxis_title="%", hovermode="x unified")
            st.plotly_chart(fig_cmp_hicp, use_container_width=True)

# ==================== TAB 5: ΕΠΙΤΟΚΙΑ ====================
with tab_irt:
    st.subheader("Μακροπρόθεσμα Επιτόκια")
    st.caption("Η απόδοση του 10ετούς κρατικού ομολόγου δείχνει το κόστος δανεισμού του κράτους και την εμπιστοσύνη της αγοράς. Υψηλότερο = μεγαλύτερο ρίσκο.")

    st.link_button("🔗 Dataset: irt_lt_mcby", "https://ec.europa.eu/eurostat/databrowser/view/irt_lt_mcby/default/table")

    sel_irt = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="irt_geo")
    code_irt = GEO_OPTIONS[sel_irt]

    with st.spinner("Φόρτωση…"):
        df_irt = fetch_eurostat("irt_lt_mcby", geo=code_irt, sinceTimePeriod="2015-01")

    if df_irt.empty:
        st.warning("Δεν βρέθηκαν δεδομένα.")
    else:
        df_irt = df_irt[["time", "value"]].rename(columns={"value": "Επιτόκιο (%)"}).sort_values("time")
        fig_irt = px.line(df_irt, x="time", y="Επιτόκιο (%)",
                          title=f"10ετές κρατικό ομόλογο — {sel_irt}", markers=True)
        fig_irt.update_layout(xaxis_title="Μήνας", yaxis_title="%", hovermode="x unified")
        st.plotly_chart(fig_irt, use_container_width=True)

    st.divider()
    st.markdown("### 🔍 Σύγκριση χωρών")
    cmp_irt = st.multiselect("Χώρες", list(GEO_OPTIONS.keys()),
                             default=["Ελλάδα", "Μέσος όρος ΕΕ"], key="irt_cmp")
    if cmp_irt:
        df_all_irt = fetch_multi("irt_lt_mcby", {k: GEO_OPTIONS[k] for k in cmp_irt},
                                 sinceTimePeriod="2015-01")
        if not df_all_irt.empty:
            fig_cmp_irt = px.line(df_all_irt, x="time", y="value", color="Χώρα", markers=True,
                                  title="Μακροπρόθεσμα επιτόκια — Σύγκριση")
            fig_cmp_irt.update_layout(xaxis_title="Μήνας", yaxis_title="%", hovermode="x unified")
            st.plotly_chart(fig_cmp_irt, use_container_width=True)
