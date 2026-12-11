import streamlit as st
from utils import fetch_eurostat

st.title("Τιμές Σπιτιών")
st.caption("Δεδομένα από το Eurostat API — prc_hpi_ooq (νοικοκυριά)")

import streamlit as st
from utils import fetch_eurostat

st.title("Τιμές Σπιτιών (δεν περιλαμβάνει Ελλάδα)")
st.caption("Δεδομένα από το Eurostat API — prc_hpi_ooq")

# Λίστα κωδικών χωρών (μπορείτε να την επεκτείνετε)
geo_options = {
    "Γερμανία": "DE",
    "Γαλλία": "FR",
    "Ιταλία": "IT",
    "Ισπανία": "ES",
    "Πορτογαλία": "PT",
    "Ολλανδία": "NL",
    "Αυστρία": "AT",
    "Βέλγιο": "BE",
    "Φινλανδία": "FI",
    "Ελλάδα": "EL",
}

selected_country = st.selectbox(
    "Επιλέξτε χώρα",
    options=list(geo_options.keys()),
    index=0,  # Προεπιλογή Γερμανία (η Ελλάδα πιθανόν να μην έχει δεδομένα)
)

with st.spinner("Φόρτωση από Eurostat…"):
    df = fetch_eurostat(
        "prc_hpi_ooq",
        lang="EN",
        geo=geo_options[selected_country],
        unit="RCH_A",
    )


if df.empty:
    st.warning("Δεν βρέθηκαν δεδομένα.")
else:
    if "time" in df.columns and "value" in df.columns:
        df_display = df[["time", "value"]].rename(columns={"value": "Κόστος κατοικίας"})
        df_display = df_display.sort_values("time")
        st.dataframe(df_display, use_container_width=True)
        st.line_chart(df_display, x="time", y="Κόστος κατοικίας")
    else:
        st.write("Επιστράφηκαν στήλες:", df.columns.tolist())
        st.dataframe(df, use_container_width=True)

if st.button("🔄 Ανανέωση δεδομένων", key="home_cost"):
    fetch_eurostat.clear()
    st.rerun()
