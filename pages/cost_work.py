import streamlit as st
import eurostat

st.title("📊 Πεδίο δοκιμών")
st.caption("Δεδομένα από το Eurostat API — teilm130 - %μεταβολή σε σχέση με το αντίστοιιχο περσινό τρίμηνο")

df1 = eurostat.get_data_df("nama_10_fte")
st.write(df1)

df2 = eurostat.get_data_df("nama_10_fte", filter_pars={"geo": ["EL", "DE"], "unit": "EUR"})
st.write(df2)

st.write(eurostat.get_pars("nama_10_fte"))
