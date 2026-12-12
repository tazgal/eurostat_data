import streamlit as st
import eurostat

st.title("📊 Πεδίο δοκιμών")
st.caption("Δεδομένα από το Eurostat API — teilm130 - %μεταβολή σε σχέση με το αντίστοιιχο περσινό τρίμηνο")

df1 = eurostat.get_data_df("nama_10_fte")
st.write(df1)

df2 = eurostat.get_data_df("nama_10_fte", filter_pars={"geo": ["EL", "DE"], "unit": "EUR"})
st.write(df2)

st.write(eurostat.get_pars("nama_10_fte"))

df3 = eurostat.get_data_df(
    "nama_10_fte",
    filter_pars={
        "unit": "EUR",
        "geo": ["EL", "DE"],
        "startPeriod": 2015,  # Από το 2010 και μετά (δέχεται string "2010" ή int 2010)
        # "endPeriod": 2024,  # Προαιρετικά: έως ποιο έτος
    },
)

st.write(df3)

# 1. Βρίσκουμε τις στήλες των ετών και τη στήλη της χώρας (geo\TIME_PERIOD)
geo_col = [c for c in df3.columns if "geo" in c][0]
year_cols = [c for c in df3.columns if c.isdigit()]

# 2. Περιστρέφουμε τον πίνακα ώστε τα έτη να γίνουν άξονας Χ (index) και οι χώρες στήλες
df_chart = df3.set_index(geo_col)[year_cols].T

col1, col2 = st.columns(2)
with col1:
    st.bar_chart(df_chart)
with col2:
    st.line_chart(df_chart)
