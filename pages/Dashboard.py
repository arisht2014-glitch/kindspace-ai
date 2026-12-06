import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="KindSpace Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("📊 KindSpace Analytics Dashboard")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Total Users", "1,245")

with col2:
    st.metric("Sessions Today", "387")

with col3:
    st.metric("Safety Score", "96%")

data = pd.DataFrame({
    "Day": ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"],
    "Interactions": [120,143,167,198,223,201,256]
})

st.subheader("User Activity")

st.line_chart(
    data.set_index("Day")
)

st.subheader("AI Usage")

chart = pd.DataFrame({
    "Category": ["Mental Health","Cyber Safety","Education","Wellbeing"],
    "Users": [45,35,20,25]
})

st.bar_chart(
    chart.set_index("Category")
)

st.success("Dashboard loaded successfully.")
