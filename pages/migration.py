import streamlit as st
import pandas as pd
import plotly.express as px
import eurostat

st.title("🌍 Μετανάστευση και Άσυλο")
st.caption("Δεδομένα από τη Eurostat — απόλυτοι αριθμοί (άτομα)")

GEO_OPTIONS = {
    "Ελλάδα": "EL", "Γερμανία": "DE", "Γαλλία": "FR",
    "Ιταλία": "IT", "Ισπανία": "ES", "Πορτογαλία": "PT",
    "Μέσος όρος ΕΕ": "EU27_2020",
}

CHART_OPTIONS = ("Γραμμή", "Ράβδοι", "Περιοχή")


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_migration(dataset: str, **filters) -> pd.DataFrame:
    """Γενική συνάρτηση ανάκτησης — ίδια λογική με fetch_defence."""
    try:
        df = eurostat.get_data_df(dataset, filter_pars=filters, flags=False)
        if df is None or df.empty:
            return pd.DataFrame()
        year_cols = [c for c in df.columns if str(c).isdigit()]
        if not year_cols:
            return pd.DataFrame()
        id_cols = [c for c in df.columns if c not in year_cols]
        df_long = df.melt(
            id_vars=id_cols, value_vars=year_cols,
            var_name="time", value_name="value",
        ).dropna(subset=["value"])
        df_long["time"] = df_long["time"].astype(str)
        return df_long[["time", "value"]].sort_values("time").reset_index(drop=True)
    except Exception as e:
        st.error(f"Σφάλμα ανάκτησης: {e}")
        return pd.DataFrame()


def draw_migration(df, kind, title, y_label, fmt, color=None, show_text=True):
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
        fig.update_traces(
            texttemplate=fmt,
            textposition="outside",
            textfont=dict(size=9 if color else 11),
        )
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


def show_metrics_single(df, fmt_val):
    if df.empty:
        return
    v = df["value"].dropna()
    if v.empty:
        return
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
            delta=f"{last_val - first_val:+,.0f}",
            delta_color="normal",
        )


def show_metrics_multi(df, fmt_val):
    if df.empty:
        return
    v = df["value"].dropna()
    if v.empty:
        return
    first_year = df["time"].iloc[0]
    last_year = df["time"].iloc[-1]
    per_country_total = df.groupby("Χώρα")["value"].sum()
    total_all = per_country_total.sum()
    mean_all = df["value"].mean()
    last_year_df = df[df["time"] == last_year]
    last_total = last_year_df["value"].sum()

    c1, c2, c3 = st.columns(3)
    c1.metric(f"Σύνολο περιόδου ({first_year}–{last_year})", fmt_val(total_all))
    c2.metric("Μέση ετήσια τιμή (όλων)", fmt_val(mean_all))
    c3.metric(f"Σύνολο {last_year}", fmt_val(last_total))

    with st.expander("Ανά χώρα — σύνολο περιόδου", expanded=False):
        summary = (
            per_country_total
            .sort_values(ascending=False)
            .reset_index()
            .rename(columns={"value": "Σύνολο περιόδου"})
        )
        summary["Σύνολο περιόδου"] = summary["Σύνολο περιόδου"].apply(fmt_val)
        st.dataframe(summary, use_container_width=True)


def render_compare_tab(dataset, fixed_filters, geo_key_prefix, chart_key_prefix,
                       title, label_text):
    """Κοινή λογική για τη σύγκριση χωρών — επαναχρησιμοποιείται και στις 3 καρτέλες."""
    st.subheader(title)
    st.caption(label_text)

    col1, col2 = st.columns(2)
    with col1:
        cmp_kind = st.radio(
            "Γράφημα", CHART_OPTIONS, horizontal=True,
            key=f"{chart_key_prefix}_chart",
        )

    cmp_geos = st.multiselect(
        "Χώρες",
        list(GEO_OPTIONS.keys()),
        default=["Ελλάδα", "Μέσος όρος ΕΕ"],
        key=f"{geo_key_prefix}_geos",
    )

    if not cmp_geos:
        st.info("Επιλέξτε τουλάχιστον μία χώρα.")
        return

    frames = []
    for label in cmp_geos:
        d = fetch_migration(
            dataset,
            geo=GEO_OPTIONS[label],
            **fixed_filters,
        )
        if not d.empty:
            d = d.copy()
            d["Χώρα"] = label
            frames.append(d)

    if not frames:
        st.warning("Δεν βρέθηκαν δεδομένα για τις επιλεγμένες χώρες.")
        return

    df_all = pd.concat(frames, ignore_index=True)
    # Συγκέντρωση ανά time και Χώρα για να αποφευχθούν διπλές τιμές
    df_all = (
        df_all.groupby(["time", "Χώρα"], as_index=False)["value"]
        .sum()
        .sort_values("time")
    )
    years_all = df_all["time"].astype(int)

    yr_cmp = st.slider(
        "Εύρος ετών (σύγκριση)",
        int(years_all.min()), int(years_all.max()),
        (int(years_all.min()), int(years_all.max())),
        key=f"{geo_key_prefix}_years",
    )
    df_cmp = df_all[years_all.between(yr_cmp[0], yr_cmp[1])].reset_index(drop=True)

    fmt_val = lambda x: f"{x:,.0f} άτομα"
    show_metrics_multi(df_cmp, fmt_val)

    draw_migration(
        df_cmp, cmp_kind,
        f"{title} — Σύγκριση χωρών",
        "Άτομα", "%{y:,.0f}",
        color="Χώρα",
        show_text=False,
    )
    show_expander(df_cmp, f"migration_compare_{dataset}.csv")


tab_cit, tab_asy, tab_man = st.tabs(
    ["🪪 Απόκτηση Ιθαγένειας", "🏠 Άσυλο", "📋 Διαχειριζόμενη Μετανάστευση"]
)


# ==================== TAB 1: ΑΠΟΚΤΗΣΗ ΙΘΑΓΕΝΕΙΑΣ ====================
with tab_cit:
    sub_cit_single, sub_cit_compare = st.tabs(["📊 Μεμονωμένη Χώρα", "🔍 Σύγκριση Χωρών"])

    with sub_cit_single:
        st.subheader("Απόκτηση Ιθαγένειας — Μεμονωμένη Χώρα")
        st.caption(
            "Αριθμός ατόμων που απέκτησαν ιθαγένεια της χώρας αναφοράς. "
            "Πηγή: tps00024 (Acquisition of citizenship)."
        )
        st.link_button(
            "🔗 Dataset: tps00024",
            "https://ec.europa.eu/eurostat/databrowser/view/tps00024/default/table",
        )

        col1, col2 = st.columns(2)
        with col1:
            cit_geo = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="cit_geo")
        with col2:
            cit_kind = st.radio("Γράφημα", CHART_OPTIONS, horizontal=True, key="cit_chart")

        with st.spinner("Φόρτωση…"):
            df_cit = fetch_migration(
                "tps00024",
                geo=GEO_OPTIONS[cit_geo],
                age="TOTAL",
                sex="T",
                unit="NR",
                sinceTimePeriod="2010",
            )

        if df_cit.empty:
            st.warning("Δεν βρέθηκαν δεδομένα.")
        else:
            # Συγκέντρωση ανά έτος (αθροίζει όλες τις προηγούμενες ιθαγένειες)
            df_cit = (
                df_cit.groupby("time", as_index=False)["value"]
                .sum()
                .sort_values("time")
            )
            years = df_cit["time"].astype(int)
            yr = st.slider("Εύρος ετών", int(years.min()), int(years.max()),
                           (int(years.min()), int(years.max())), key="cit_years")
            df_f = df_cit[years.between(yr[0], yr[1])].reset_index(drop=True)

            fmt_val = lambda x: f"{x:,.0f} άτομα"
            show_metrics_single(df_f, fmt_val)

            draw_migration(
                df_f, cit_kind,
                f"Απόκτηση Ιθαγένειας — {cit_geo}",
                "Άτομα", "%{y:,.0f}",
            )
            show_expander(df_f, f"citizenship_{GEO_OPTIONS[cit_geo]}.csv")

    with sub_cit_compare:
        render_compare_tab(
            dataset="tps00024",
            fixed_filters=dict(
                age="TOTAL",
                sex="T",
                unit="NR",
                sinceTimePeriod="2010",
            ),
            geo_key_prefix="cit_cmp",
            chart_key_prefix="cit_cmp",
            title="Απόκτηση Ιθαγένειας",
            label_text="Σύγκριση χωρών — αριθμός ατόμων που απέκτησαν ιθαγένεια.",
        )


# ==================== TAB 2: ΑΣΥΛΟ ====================
with tab_asy:
    sub_asy_single, sub_asy_compare = st.tabs(["📊 Μεμονωμένη Χώρα", "🔍 Σύγκριση Χωρών"])

    with sub_asy_single:
        st.subheader("Άσυλο — Μεμονωμένη Χώρα")
        st.caption(
            "Αριθμός ατόμων που υπέβαλαν αίτηση πρώτης φοράς για διεθνή προστασία. "
            "Πηγή: tps00191 (Asylum applicants by type — annual aggregated data)."
        )
        st.link_button(
            "🔗 Dataset: tps00191",
            "https://ec.europa.eu/eurostat/databrowser/view/tps00191/default/table",
        )

        col1, col2 = st.columns(2)
        with col1:
            asy_geo = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="asy_geo")
        with col2:
            asy_kind = st.radio("Γράφημα", CHART_OPTIONS, horizontal=True, key="asy_chart")

        with st.spinner("Φόρτωση…"):
            df_asy = fetch_migration(
                "tps00191",
                geo=GEO_OPTIONS[asy_geo],
                citizen="EXT_EU27_2020",
                sex="T",
                age="TOTAL",
                applicant="FRST",
                unit="PER",
                sinceTimePeriod="2014",
            )

        if df_asy.empty:
            st.warning("Δεν βρέθηκαν δεδομένα.")
        else:
            df_asy = (
                df_asy.groupby("time", as_index=False)["value"]
                .sum()
                .sort_values("time")
            )
            years = df_asy["time"].astype(int)
            yr = st.slider("Εύρος ετών", int(years.min()), int(years.max()),
                           (int(years.min()), int(years.max())), key="asy_years")
            df_f = df_asy[years.between(yr[0], yr[1])].reset_index(drop=True)

            fmt_val = lambda x: f"{x:,.0f} άτομα"
            show_metrics_single(df_f, fmt_val)

            draw_migration(
                df_f, asy_kind,
                f"Αιτούντες Άσυλο (πρώτη αίτηση) — {asy_geo}",
                "Άτομα", "%{y:,.0f}",
            )
            show_expander(df_f, f"asylum_{GEO_OPTIONS[asy_geo]}.csv")

    with sub_asy_compare:
        render_compare_tab(
            dataset="tps00191",
            fixed_filters=dict(
                citizen="EXT_EU27_2020",
                sex="T",
                age="TOTAL",
                applicant="FRST",
                unit="PER",
                sinceTimePeriod="2014",
            ),
            geo_key_prefix="asy_cmp",
            chart_key_prefix="asy_cmp",
            title="Άσυλο (πρώτη αίτηση)",
            label_text="Σύγκριση χωρών — αριθμός αιτούντων άσυλο πρώτης φοράς.",
        )


# ==================== TAB 3: ΔΙΑΧΕΙΡΙΖΟΜΕΝΗ ΜΕΤΑΝΑΣΤΕΥΣΗ ====================
with tab_man:
    sub_man_single, sub_man_compare = st.tabs(["📊 Μεμονωμένη Χώρα", "🔍 Σύγκριση Χωρών"])

    with sub_man_single:
        st.subheader("Διαχειριζόμενη Μετανάστευση — Μεμονωμένη Χώρα")
        st.caption(
            "Αριθμός πρώτων αδειών διαμονής που χορηγήθηκαν σε υπηκόους τρίτων χωρών. "
            "Πηγή: tps00170 (First permits by reason)."
        )
        st.link_button(
            "🔗 Dataset: tps00170",
            "https://ec.europa.eu/eurostat/databrowser/view/tps00170/default/table",
        )

        col1, col2 = st.columns(2)
        with col1:
            man_geo = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="man_geo")
        with col2:
            man_kind = st.radio("Γράφημα", CHART_OPTIONS, horizontal=True, key="man_chart")

        with st.spinner("Φόρτωση…"):
            df_man = fetch_migration(
                "tps00170",
                geo=GEO_OPTIONS[man_geo],
                unit="NR",
                sinceTimePeriod="2014",
            )

        if df_man.empty:
            st.warning("Δεν βρέθηκαν δεδομένα.")
        else:
            df_man = (
                df_man.groupby("time", as_index=False)["value"]
                .sum()
                .sort_values("time")
            )
            years = df_man["time"].astype(int)
            yr = st.slider("Εύρος ετών", int(years.min()), int(years.max()),
                           (int(years.min()), int(years.max())), key="man_years")
            df_f = df_man[years.between(yr[0], yr[1])].reset_index(drop=True)

            fmt_val = lambda x: f"{x:,.0f} άτομα"
            show_metrics_single(df_f, fmt_val)

            draw_migration(
                df_f, man_kind,
                f"Πρώτες Άδειες Διαμονής — {man_geo}",
                "Άτομα", "%{y:,.0f}",
            )
            show_expander(df_f, f"managed_migration_{GEO_OPTIONS[man_geo]}.csv")

    with sub_man_compare:
        render_compare_tab(
            dataset="tps00170",
            fixed_filters=dict(
                unit="NR",
                sinceTimePeriod="2014",
            ),
            geo_key_prefix="man_cmp",
            chart_key_prefix="man_cmp",
            title="Διαχειριζόμενη Μετανάστευση",
            label_text="Σύγκριση χωρών — αριθμός πρώτων αδειών διαμονής.",
        )
