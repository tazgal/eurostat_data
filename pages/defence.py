import streamlit as st
import pandas as pd
import plotly.express as px
from pyeurostat import EuroStatExplorer

st.title("🛡️ Στρατιωτικές Δαπάνες")
st.caption("Δεδομένα από τη Eurostat — gov_10a_exp (COFOG)")

# Αρχικοποίηση του explorer (μία φορά)
es = EuroStatExplorer()

GEO_OPTIONS = {
    "Ελλάδα": "EL", "Γερμανία": "DE", "Γαλλία": "FR",
    "Ιταλία": "IT", "Ισπανία": "ES", "Πορτογαλία": "PT",
    "Μέσος όρος ΕΕ": "EU27_2020",
}

COFOG_OPTIONS = {
    "Άμυνα (σύνολο)": "GF02",
    "Στρατιωτική άμυνα": "GF0201",
    "Πολιτική άμυνα": "GF0202",
    "Ξένη στρατιωτική βοήθεια": "GF0203",
    "Έρευνα & Ανάπτυξη Άμυνας": "GF0204",
}

UNIT_OPTIONS = {
    "Ποσοστό ΑΕΠ (%)": "PC_GDP",
    "Εκατομμύρια ευρώ": "MIO_EUR",
    "Ποσοστό συνολικών δαπανών (%)": "PC_TOT",
}

# ==================== ΒΟΗΘΗΤΙΚΕΣ ====================
@st.cache_data(ttl=86400, show_spinner=False)
def fetch_defence(geo: str, cofog: str, unit: str) -> pd.DataFrame:
    """Κατεβάζει δεδομένα από το gov_10a_exp με φίλτρα, χρησιμοποιώντας pyeurostat."""
    try:
        df = es.client.get_data_df(
            "gov_10a_exp",
            filter_pars={
                "freq": "A",  
                "geo": geo,
                "sector": "S13",
                "cofog99": cofog,
                "na_item": "TE",
                "unit": unit,
                "startPeriod": "2010",
            },
            flags=True,  # Δουλεύει σωστά με pyeurostat
        )
        if df is None or df.empty:
            return pd.DataFrame()

        # Μετατροπή από wide σε long (η pyeurostat επιστρέφει έτη ως στήλες)
        year_cols = [c for c in df.columns if str(c).isdigit()]
        if not year_cols:
            return pd.DataFrame()

        df_long = df.melt(
            id_vars=[c for c in df.columns if c not in year_cols],
            value_vars=year_cols,
            var_name="time",
            value_name="value",
        ).dropna(subset=["value"])
        df_long["time"] = df_long["time"].astype(str)
        return df_long[["time", "value"]].sort_values("time").reset_index(drop=True)
    except Exception as e:
        st.error(f"Σφάλμα ανάκτησης: {e}")
        return pd.DataFrame()


def draw_defence(df, kind, title, y_label, fmt, color=None, show_text=True):
    if df.empty:
        return
    if kind == "Γραμμή":
        fig = px.line(df, x="time", y="value", color=color, markers=True, title=title)
        if show_text:
            fig.update_traces(mode="lines+markers+text", texttemplate=fmt, textposition="top center")
    else:
        fig = px.bar(df, x="time", y="value", color=color, title=title,
                     barmode="group" if color else "relative")
        if show_text:
            fig.update_traces(texttemplate=fmt, textposition="outside")
    fig.update_layout(xaxis_title="Έτος", yaxis_title=y_label, hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)


def show_expander(df, filename):
    if df is not None and not df.empty:
        with st.expander("Πίνακας δεδομένων & λήψη CSV", expanded=False):
            st.dataframe(df, use_container_width=True)
            st.download_button(
                "⬇️ Λήψη CSV",
                df.to_csv(index=False).encode("utf-8"),
                file_name=filename,
                mime="text/csv",
                key=f"dl_{filename}",
            )


# ==================== TABS ====================
tab_single, tab_compare = st.tabs(["📊 Ανάλυση Χώρας", "🔍 Σύγκριση Χωρών"])

# ---------- TAB 1: ΜΕΜΟΝΩΜΕΝΗ ΧΩΡΑ ----------
with tab_single:
    st.subheader("Στρατιωτικές Δαπάνες — Μεμονωμένη Χώρα")
    st.caption(
        "Το COFOG GF02 καλύπτει όλες τις δαπάνες της γενικής κυβέρνησης για την άμυνα. "
        "Το PC_GDP δείχνει το ποσοστό του ΑΕΠ (στόχος ΝΑΤΟ 2%), το PC_TOT δείχνει το μερίδιο "
        "των συνολικών κρατικών δαπανών που πηγαίνει στην άμυνα."
    )

    st.link_button(
        "🔗 Dataset: gov_10a_exp",
        "https://ec.europa.eu/eurostat/databrowser/view/gov_10a_exp/default/table",
    )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        sel_geo = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="def_geo")
        code_geo = GEO_OPTIONS[sel_geo]
    with col2:
        sel_cofog = st.selectbox("Κατηγορία COFOG", list(COFOG_OPTIONS.keys()), key="def_cofog")
        code_cofog = COFOG_OPTIONS[sel_cofog]
    with col3:
        sel_unit = st.selectbox("Μονάδα", list(UNIT_OPTIONS.keys()), key="def_unit")
        code_unit = UNIT_OPTIONS[sel_unit]
    with col4:
        kind = st.radio("Γράφημα", ("Γραμμή", "Ράβδοι"), horizontal=True, key="def_chart")

    with st.spinner("Φόρτωση…"):
        df = fetch_defence(code_geo, code_cofog, code_unit)

    if df.empty:
        st.warning("Δεν βρέθηκαν δεδομένα για αυτόν τον συνδυασμό.")
    else:
        years = df["time"].astype(int)
        yr_range = st.slider(
            "Εύρος ετών",
            int(years.min()), int(years.max()),
            (int(years.min()), int(years.max())),
            key="def_years",
        )
        df_f = df[years.between(yr_range[0], yr_range[1])].reset_index(drop=True)

        fmt = "%{y:.2f}%" if code_unit in ("PC_GDP", "PC_TOT") else "%{y:,.0f}"
        y_label = sel_unit

        draw_defence(
            df_f, kind,
            f"{sel_cofog} — {sel_geo} ({sel_unit})",
            y_label, fmt,
        )
        show_expander(df_f, f"defence_{code_geo}_{code_cofog}_{code_unit}.csv")

# ---------- TAB 2: ΣΥΓΚΡΙΣΗ ----------
with tab_compare:
    st.subheader("Σύγκριση Χωρών — Στρατιωτικές Δαπάνες")
    st.caption(
        "Επιλέξτε χώρες για να συγκρίνετε την ίδια κατηγορία COFOG και την ίδια μονάδα μέτρησης. "
        "Το PC_GDP είναι το πιο κατάλληλο για διεθνείς συγκρίσεις."
    )

    col1, col2 = st.columns(2)
    with col1:
        cmp_cofog = st.selectbox("Κατηγορία COFOG", list(COFOG_OPTIONS.keys()), key="cmp_cofog")
        cmp_cofog_code = COFOG_OPTIONS[cmp_cofog]
    with col2:
        cmp_unit = st.selectbox("Μονάδα", list(UNIT_OPTIONS.keys()), key="cmp_unit")
        cmp_unit_code = UNIT_OPTIONS[cmp_unit]

    cmp_geos = st.multiselect(
        "Χώρες",
        list(GEO_OPTIONS.keys()),
        default=["Ελλάδα", "Μέσος όρος ΕΕ"],
        key="cmp_geos",
    )

    if not cmp_geos:
        st.info("Επιλέξτε τουλάχιστον μία χώρα.")
    else:
        frames = []
        for label in cmp_geos:
            d = fetch_defence(GEO_OPTIONS[label], cmp_cofog_code, cmp_unit_code)
            if not d.empty:
                d = d.copy()
                d["Χώρα"] = label
                frames.append(d)

        if not frames:
            st.warning("Δεν βρέθηκαν δεδομένα για τις επιλεγμένες χώρες.")
        else:
            df_all = pd.concat(frames, ignore_index=True).sort_values("time")
            years_all = df_all["time"].astype(int)

            yr_cmp = st.slider(
                "Εύρος ετών (σύγκριση)",
                int(years_all.min()), int(years_all.max()),
                (int(years_all.min()), int(years_all.max())),
                key="cmp_years",
            )
            df_cmp = df_all[years_all.between(yr_cmp[0], yr_cmp[1])].reset_index(drop=True)

            fmt = "%{y:.2f}%" if cmp_unit_code in ("PC_GDP", "PC_TOT") else "%{y:,.0f}"
            draw_defence(
                df_cmp, "Γραμμή",
                f"{cmp_cofog} — Σύγκριση ({cmp_unit})",
                cmp_unit, fmt,
                color="Χώρα",
                show_text=False,
            )
            show_expander(df_cmp, f"defence_comparison_{cmp_cofog_code}_{cmp_unit_code}.csv")
