import streamlit as st
import pandas as pd
import plotly.express as px
from utils import fetch_eurostat

st.title("👷 Απασχόληση & Μισθοί στην Ελλάδα")
st.caption("Δεδομένα από τη Eurostat: απασχόληση ανά κλάδο, μέσος μισθός, κόστος εργασίας")

# Επιλογές χωρών (ίδιες με τα άλλα tabs)
GEO_OPTIONS = {
    "Ελλάδα": "EL", "Γερμανία": "DE", "Γαλλία": "FR",
    "Ιταλία": "IT", "Ισπανία": "ES", "Πορτογαλία": "PT",
    "Μέσος όρος ΕΕ": "EU27_2020",
}

# Αντιστοίχιση κλάδων NACE Rev.2 (βασικοί)
NACE_OPTIONS = {
    "Σύνολο οικονομίας (B-S)": "B-S",
    "Γεωργία, δασοκομία, αλιεία (A)": "A",
    "Βιομηχανία (B-E)": "B-E",
    "Κατασκευές (F)": "F",
    "Εμπόριο, μεταφορές, φιλοξενία (G-I)": "G-I",
    "Πληροφόρηση & επικοινωνία (J)": "J",
    "Χρηματοοικονομικά & ασφάλειες (K)": "K",
    "Δημόσια διοίκηση, εκπαίδευση, υγεία (O-Q)": "O-Q",
}

tab_emp, tab_salary, tab_cost = st.tabs([
    "📊 Απασχόληση ανά κλάδο (lfsa_eisn2)",
    "💰 Μέσος μισθός (nama_10_fte)",
    "📈 Κόστος εργασίας (lc_lci_r2_a)",
])

# ==================== TAB 1: ΑΠΑΣΧΟΛΗΣΗ ====================
with tab_emp:
    st.subheader("Απασχολούμενοι ανά Οικονομικό Κλάδο")
    st.caption("Δείχνει πόσα άτομα (σε χιλιάδες) εργάζονται σε κάθε τομέα της οικονομίας. Βοηθά να δείτε τη διάρθρωση της απασχόλησης.")

    st.link_button("🔗 Dataset: lfsa_eisn2", "https://ec.europa.eu/eurostat/databrowser/view/lfsa_eisn2/default/table")

    col1, col2, col3 = st.columns(3)
    with col1:
        sel_geo_emp = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="emp_geo")
        code_geo_emp = GEO_OPTIONS[sel_geo_emp]
    with col2:
        sel_nace_emp = st.selectbox("Κλάδος", list(NACE_OPTIONS.keys()), key="emp_nace")
        code_nace_emp = NACE_OPTIONS[sel_nace_emp]
    with col3:
        chart_type_emp = st.radio("Γράφημα", ["Γραμμή", "Ράβδοι"], horizontal=True, key="emp_chart")

    with st.spinner("Φόρτωση…"):
        df_emp = fetch_eurostat(
            "lfsa_eisn2", geo=code_geo_emp, nace_r2=code_nace_emp,
            unit="THS_PER", age="Y15-74", sex="T",
            sinceTimePeriod="2010",
        )

    if df_emp.empty:
        st.warning("Δεν βρέθηκαν δεδομένα για αυτόν τον συνδυασμό.")
    else:
        df_emp = df_emp[["time", "value"]].rename(columns={"value": "Χιλιάδες άτομα"}).sort_values("time")
        
        if chart_type_emp == "Γραμμή":
            fig_emp = px.line(df_emp, x="time", y="Χιλιάδες άτομα", markers=True,
                              title=f"Απασχόληση — {sel_geo_emp} / {sel_nace_emp}")
        else:
            fig_emp = px.bar(df_emp, x="time", y="Χιλιάδες άτομα",
                             title=f"Απασχόληση — {sel_geo_emp} / {sel_nace_emp}")
        
        # Εμφάνιση τιμών πάνω στις μπάρες/σημεία
        # Για το μεμονωμένο γράφημα μισθού:
        fig_sal.update_traces(texttemplate='%{y:,.0f}', textposition='outside')
        
        # Για το γράφημα σύγκρισης μισθών:
        fig_cmp_sal.update_traces(texttemplate='%{y:,.0f}', textposition='top center')
        st.plotly_chart(fig_emp, use_container_width=True)

    st.divider()
    st.markdown("### 🔍 Σύγκριση χωρών (ίδιος κλάδος)")
    cmp_emp = st.multiselect("Χώρες", list(GEO_OPTIONS.keys()), default=["Ελλάδα", "Μέσος όρος ΕΕ"], key="emp_cmp")
    if cmp_emp:
        frames = []
        for label in cmp_emp:
            d = fetch_eurostat("lfsa_eisn2", geo=GEO_OPTIONS[label], nace_r2=code_nace_emp,
                               unit="THS_PER", age="Y15-74", sex="T", sinceTimePeriod="2010")
            if not d.empty:
                d = d[["time", "value"]].copy()
                d["Χώρα"] = label
                frames.append(d)
        if frames:
            df_all_emp = pd.concat(frames, ignore_index=True).sort_values("time")
            fig_cmp_emp = px.line(df_all_emp, x="time", y="value", color="Χώρα", markers=True,
                                  title=f"Απασχόληση — {sel_nace_emp}")
            fig_cmp_emp.update_traces(texttemplate='%{y:.0f}', textposition='top center')
            fig_cmp_emp.update_layout(xaxis_title="Έτος", yaxis_title="Χιλιάδες άτομα", hovermode="x unified")
            st.plotly_chart(fig_cmp_emp, use_container_width=True)

# ==================== TAB 2: ΜΕΣΟΣ ΜΙΣΘΟΣ ====================
with tab_salary:
    st.subheader("Μέσος Ετήσιος Μισθός (Πλήρους Απασχόλησης)")
    st.caption("Το μέσο ετήσιο εισόδημα ανά εργαζόμενο σε ευρώ. Δεν αναλύεται ανά κλάδο, αλλά δίνει το γενικό επίπεδο αμοιβών.")

    st.link_button("🔗 Dataset: nama_10_fte", "https://ec.europa.eu/eurostat/databrowser/view/nama_10_fte/default/table")

    col1, col2 = st.columns(2)
    with col1:
        sel_geo_sal = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="sal_geo")
        code_geo_sal = GEO_OPTIONS[sel_geo_sal]
    with col2:
        chart_type_sal = st.radio("Γράφημα", ["Γραμμή", "Ράβδοι"], horizontal=True, key="sal_chart")

    with st.spinner("Φόρτωση…"):
        df_sal = fetch_eurostat(
            "nama_10_fte", geo=code_geo_sal, unit="EUR",
            sinceTimePeriod="2010",
        )

    if df_sal.empty:
        st.warning("Δεν βρέθηκαν δεδομένα.")
    else:
        df_sal = df_sal[["time", "value"]].rename(columns={"value": "Ευρώ"}).sort_values("time")
        
        if chart_type_sal == "Γραμμή":
            fig_sal = px.line(df_sal, x="time", y="Ευρώ", markers=True,
                              title=f"Μέσος μισθός — {sel_geo_sal}")
        else:
            fig_sal = px.bar(df_sal, x="time", y="Ευρώ",
                             title=f"Μέσος μισθός — {sel_geo_sal}")
        
        # ΔΙΟΡΘΩΣΗ: Σωστή σύνταξη texttemplate (€ πριν το %{y})
        fig_sal.update_traces(texttemplate='€%{y:,.0f}', textposition='outside')
        fig_sal.update_layout(xaxis_title="Έτος", yaxis_title="Ευρώ", hovermode="x unified")
        st.plotly_chart(fig_sal, use_container_width=True)

    st.divider()
    st.markdown("### 🔍 Σύγκριση χωρών")
    cmp_sal = st.multiselect("Χώρες", list(GEO_OPTIONS.keys()), default=["Ελλάδα", "Μέσος όρος ΕΕ"], key="sal_cmp")
    if cmp_sal:
        frames = []
        for label in cmp_sal:
            d = fetch_eurostat("nama_10_fte", geo=GEO_OPTIONS[label], unit="EUR", sinceTimePeriod="2010")
            if not d.empty:
                d = d[["time", "value"]].copy()
                d["Χώρα"] = label
                frames.append(d)
        if frames:
            df_all_sal = pd.concat(frames, ignore_index=True).sort_values("time")
            fig_cmp_sal = px.line(df_all_sal, x="time", y="value", color="Χώρα", markers=True,
                                  title="Μέσος μισθός — Σύγκριση")
            # ΔΙΟΡΘΩΣΗ: Σωστή σύνταξη texttemplate
            fig_cmp_sal.update_traces(texttemplate='€%{y:,.0f}', textposition='top center')
            fig_cmp_sal.update_layout(xaxis_title="Έτος", yaxis_title="Ευρώ", hovermode="x unified")
            st.plotly_chart(fig_cmp_sal, use_container_width=True)

# ==================== TAB 3: ΚΟΣΤΟΣ ΕΡΓΑΣΙΑΣ ====================
with tab_cost:
    st.subheader("Ετήσια Μεταβολή Κόστους Εργασίας")
    st.caption("Δείχνει την ποσοστιαία αύξηση/μείωση του ωριαίου κόστους εργασίας σε σχέση με την προηγούμενη χρονιά. Θετικό = ακριβότερη εργασία.")

    st.link_button("🔗 Dataset: lc_lci_r2_a", "https://ec.europa.eu/eurostat/databrowser/view/lc_lci_r2_a/default/table")

    col1, col2, col3 = st.columns(3)
    with col1:
        sel_geo_cost = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="cost_geo")
        code_geo_cost = GEO_OPTIONS[sel_geo_cost]
    with col2:
        sel_nace_cost = st.selectbox("Κλάδος", list(NACE_OPTIONS.keys()), key="cost_nace")
        code_nace_cost = NACE_OPTIONS[sel_nace_cost]
    with col3:
        chart_type_cost = st.radio("Γράφημα", ["Γραμμή", "Ράβδοι"], horizontal=True, key="cost_chart")

    with st.spinner("Φόρτωση…"):
        df_cost = fetch_eurostat(
            "lc_lci_r2_a", geo=code_geo_cost, nace_r2=code_nace_cost,
            unit="PCH_SM", sinceTimePeriod="2010",
        )

    if df_cost.empty:
        st.warning("Δεν βρέθηκαν δεδομένα για αυτόν τον συνδυασμό.")
    else:
        df_cost = df_cost[["time", "value"]].rename(columns={"value": "Μεταβολή (%)"}).sort_values("time")
        
        if chart_type_cost == "Γραμμή":
            fig_cost = px.line(df_cost, x="time", y="Μεταβολή (%)", markers=True,
                               title=f"Κόστος εργασίας — {sel_geo_cost} / {sel_nace_cost}")
        else:
            fig_cost = px.bar(df_cost, x="time", y="Μεταβολή (%)",
                              title=f"Κόστος εργασίας — {sel_geo_cost} / {sel_nace_cost}")
        
        # ΔΙΟΡΘΩΣΗ: Το % ως κείμενο πριν από την τιμή
        fig_cost.update_traces(texttemplate='%{y:.1f}%', textposition='outside')
        fig_cost.update_layout(xaxis_title="Έτος", yaxis_title="% μεταβολή", hovermode="x unified")
        st.plotly_chart(fig_cost, use_container_width=True)

    st.divider()
    st.markdown("### 🔍 Σύγκριση χωρών (ίδιος κλάδος)")
    cmp_cost = st.multiselect("Χώρες", list(GEO_OPTIONS.keys()), default=["Ελλάδα", "Μέσος όρος ΕΕ"], key="cost_cmp")
    if cmp_cost:
        frames = []
        for label in cmp_cost:
            d = fetch_eurostat("lc_lci_r2_a", geo=GEO_OPTIONS[label], nace_r2=code_nace_cost,
                               unit="PCH_SM", sinceTimePeriod="2010")
            if not d.empty:
                d = d[["time", "value"]].copy()
                d["Χώρα"] = label
                frames.append(d)
        if frames:
            df_all_cost = pd.concat(frames, ignore_index=True).sort_values("time")
            fig_cmp_cost = px.line(df_all_cost, x="time", y="value", color="Χώρα", markers=True,
                                   title=f"Κόστος εργασίας — {sel_nace_cost}")
            fig_cmp_cost.update_traces(texttemplate='%{y:.1f}%', textposition='top center')
            fig_cmp_cost.update_layout(xaxis_title="Έτος", yaxis_title="% μεταβολή", hovermode="x unified")
            st.plotly_chart(fig_cmp_cost, use_container_width=True)
