import streamlit as st
import pandas as pd
import plotly.express as px
import eurostat

st.title("🛡️ Στρατιωτικές Δαπάνες")
st.caption("Δεδομένα από τη Eurostat — gov_10a_exp (COFOG)")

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

CHART_OPTIONS = ("Γραμμή", "Ράβδοι", "Περιοχή")


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_defence(geo: str, cofog: str, unit: str) -> pd.DataFrame:
    """Κατεβάζει δεδομένα από το gov_10a_exp και τα μετατρέπει σε long format."""
    try:
        df = eurostat.get_data_df(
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
            flags=False,
        )
        if df is None or df.empty:
            return pd.DataFrame()

        year_cols = [c for c in df.columns if str(c).isdigit()]
        if not year_cols:
            return pd.DataFrame()

        id_cols = [c for c in df.columns if c not in year_cols]
        df_long = df.melt(
            id_vars=id_cols,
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
        if show_text and not color:
            fig.update_traces(mode="lines+markers+text", texttemplate=fmt, textposition="top center")
    elif kind == "Περιοχή":
        fig = px.area(df, x="time", y="value", color=color, title=title)
    else:  # Ράβδοι
        fig = px.bar(df, x="time", y="value", color=color, title=title,
                     barmode="group" if color else "relative")
        if not color:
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


def show_metrics_single(df, unit_code, is_absolute=False):
    """Metrics για μία χώρα (ή μία σειρά)."""
    if df.empty:
        return
    v = df["value"].dropna()
    if v.empty:
        return

    # Μετατροπή σε δισ. ευρώ αν είναι απόλυτα
    if is_absolute:
        v = v / 1000.0
        suffix = " δισ. €"
        fmt_val = lambda x: f"{x:,.1f}{suffix}"
    elif unit_code in ("PC_GDP", "PC_TOT"):
        suffix = "%"
        fmt_val = lambda x: f"{x:,.2f}{suffix}"
    else:
        suffix = " εκ. €"
        fmt_val = lambda x: f"{x:,.0f}{suffix}"

    first_year = df["time"].iloc[0]
    last_year = df["time"].iloc[-1]
    first_val = v.iloc[0]
    last_val = v.iloc[-1]
    total = v.sum()
    mean = v.mean()
    change_pct = ((last_val - first_val) / first_val * 100) if first_val != 0 else None

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"Τελευταία τιμή ({last_year})", fmt_val(last_val))
    c2.metric("Μέση ετήσια τιμή", fmt_val(mean))
    c3.metric(f"Σύνολο περιόδου ({first_year}–{last_year})", fmt_val(total))
    if change_pct is not None:
        c4.metric(
            f"Μεταβολή {first_year}→{last_year}",
            f"{change_pct:+.1f}%",
            delta=f"{last_val - first_val:+,.1f}",
            delta_color="normal",
        )


def show_metrics_multi(df, unit_code, is_absolute=False):
    """Metrics για πολλές χώρες — συνολικό άθροισμα και ανά χώρα."""
    if df.empty:
        return
    v = df["value"].dropna()
    if v.empty:
        return

    if is_absolute:
        v = v / 1000.0
        suffix = " δισ. €"
        fmt_val = lambda x: f"{x:,.1f}{suffix}"
    elif unit_code in ("PC_GDP", "PC_TOT"):
        suffix = "%"
        fmt_val = lambda x: f"{x:,.2f}{suffix}"
    else:
        suffix = " εκ. €"
        fmt_val = lambda x: f"{x:,.0f}{suffix}"

    first_year = df["time"].iloc[0]
    last_year = df["time"].iloc[-1]
    total_all = v.sum()
    mean_all = v.mean()
    last_year_df = df[df["time"] == last_year]
    last_total = last_year_df["value"].sum() / (1000.0 if is_absolute else 1.0)

    c1, c2, c3 = st.columns(3)
    c1.metric(f"Σύνολο περιόδου ({first_year}–{last_year})", fmt_val(total_all))
    c2.metric("Μέση ετήσια τιμή (όλων)", fmt_val(mean_all))
    c3.metric(f"Σύνολο {last_year}", fmt_val(last_total))

    # Ανά χώρα summary
    with st.expander("Ανά χώρα — σύνολο περιόδου", expanded=False):
        summary = (
            df.assign(value=df["value"] / (1000.0 if is_absolute else 1.0))
            .groupby("Χώρα")["value"]
            .sum()
            .sort_values(ascending=False)
            .reset_index()
            .rename(columns={"value": "Σύνολο περιόδου"})
        )
        st.dataframe(summary, use_container_width=True)


tab_absolute, tab_single, tab_compare = st.tabs(
    ["💶 Απόλυτα Μεγέθη", "📊 Ανάλυση Χώρας", "🔍 Σύγκριση Χωρών"]
)


# ==================== TAB 1: ΑΠΟΛΥΤΑ ΜΕΓΕΘΗ ====================
with tab_absolute:
    st.subheader("Στρατιωτικές Δαπάνες — Απόλυτα Μεγέθη (δισ. ευρώ)")
    st.caption(
        "Απόλυτες στρατιωτικές δαπάνες γενικής κυβέρνησης (COFOG GF02), σε δισεκατομμύρια ευρώ. "
        "Κατάλληλο για σύγκριση του όγκου των δαπανών μεταξύ χωρών, αλλά δεν αντανακλά τη σχετική επιβάρυνση του ΑΕΠ."
    )
    st.link_button(
        "🔗 Dataset: gov_10a_exp",
        "https://ec.europa.eu/eurostat/databrowser/view/gov_10a_exp/default/table",
    )

    col1, col2 = st.columns(2)
    with col1:
        abs_cofog = st.selectbox("Κατηγορία COFOG", list(COFOG_OPTIONS.keys()), key="abs_cofog")
        abs_cofog_code = COFOG_OPTIONS[abs_cofog]
    with col2:
        abs_kind = st.radio("Γράφημα", CHART_OPTIONS, horizontal=True, key="abs_chart")

    abs_geos = st.multiselect(
        "Χώρες",
        list(GEO_OPTIONS.keys()),
        default=["Ελλάδα", "Γερμανία", "Γαλλία", "Ιταλία", "Μέσος όρος ΕΕ"],
        key="abs_geos",
    )

    if not abs_geos:
        st.info("Επιλέξτε τουλάχιστον μία χώρα.")
    else:
        frames = []
        for label in abs_geos:
            d = fetch_defence(GEO_OPTIONS[label], abs_cofog_code, "MIO_EUR")
            if not d.empty:
                d = d.copy()
                d["Χώρα"] = label
                frames.append(d)

        if not frames:
            st.warning("Δεν βρέθηκαν δεδομένα για τις επιλεγμένες χώρες.")
        else:
            df_abs = pd.concat(frames, ignore_index=True).sort_values("time")
            df_abs["value"] = df_abs["value"] / 1000.0  # εκατ. -> δισ.
            years_abs = df_abs["time"].astype(int)

            yr_abs = st.slider(
                "Εύρος ετών",
                int(years_abs.min()), int(years_abs.max()),
                (int(years_abs.min()), int(years_abs.max())),
                key="abs_years",
            )
            df_abs_f = df_abs[years_abs.between(yr_abs[0], yr_abs[1])].reset_index(drop=True)

            # Metrics
            show_metrics_multi(df_abs_f, "MIO_EUR", is_absolute=True)

            draw_defence(
                df_abs_f,
                abs_kind,
                f"{abs_cofog} — Απόλυτα μεγέθη (δισ. ευρώ)",
                "Δισεκατομμύρια ευρώ",
                "%{y:,.1f}",
                color="Χώρα",
                show_text=False,
            )
            show_expander(df_abs_f, f"defence_absolute_{abs_cofog_code}.csv")


# ==================== TAB 2: ΑΝΑΛΥΣΗ ΧΩΡΑΣ ====================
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
        kind = st.radio("Γράφημα", CHART_OPTIONS, horizontal=True, key="def_chart")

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

        # Metrics
        show_metrics_single(df_f, code_unit, is_absolute=False)

        fmt = "%{y:.2f}%" if code_unit in ("PC_GDP", "PC_TOT") else "%{y:,.0f}"
        draw_defence(df_f, kind, f"{sel_cofog} — {sel_geo} ({sel_unit})", sel_unit, fmt)
        show_expander(df_f, f"defence_{code_geo}_{code_cofog}_{code_unit}.csv")


# ==================== TAB 3: ΣΥΓΚΡΙΣΗ ΧΩΡΩΝ ====================
with tab_compare:
    st.subheader("Σύγκριση Χωρών — Στρατιωτικές Δαπάνες")
    st.caption(
        "Επιλέξτε χώρες για να συγκρίνετε την ίδια κατηγορία COFOG και την ίδια μονάδα μέτρησης. "
        "Το PC_GDP είναι το πιο κατάλληλο για διεθνείς συγκρίσεις."
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        cmp_cofog = st.selectbox("Κατηγορία COFOG", list(COFOG_OPTIONS.keys()), key="cmp_cofog")
        cmp_cofog_code = COFOG_OPTIONS[cmp_cofog]
    with col2:
        cmp_unit = st.selectbox("Μονάδα", list(UNIT_OPTIONS.keys()), key="cmp_unit")
        cmp_unit_code = UNIT_OPTIONS[cmp_unit]
    with col3:
        cmp_kind = st.radio("Γράφημα", CHART_OPTIONS, horizontal=True, key="cmp_chart")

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

            # Metrics
            show_metrics_multi(df_cmp, cmp_unit_code, is_absolute=False)

            fmt = "%{y:.2f}%" if cmp_unit_code in ("PC_GDP", "PC_TOT") else "%{y:,.0f}"
            draw_defence(df_cmp, cmp_kind, f"{cmp_cofog} — Σύγκριση ({cmp_unit})",
                         cmp_unit, fmt, color="Χώρα", show_text=False)
            show_expander(df_cmp, f"defence_comparison_{cmp_cofog_code}_{cmp_unit_code}.csv")
