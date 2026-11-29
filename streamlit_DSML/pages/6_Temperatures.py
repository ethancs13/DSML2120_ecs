import streamlit as st
import pandas as pd
import requests
import plotly.express as px
import time

st.set_page_config(page_title="Live temperature readings", page_icon="🌡️", layout="wide")
# Disable fade/transition so charts don't blink between reruns
st.markdown("""
    <style>
      [data-testid="stPlotlyChart"], .stPlotlyChart, .stElementContainer {
        transition: none !important;
        opacity: 1 !important;
      }
    </style>
""", unsafe_allow_html=True)

st.title("🌡️ Live Temperature Readings")

lat, lon = 39.7392, -104.9903  # Denver
wurl = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,wind_speed_10m&timezone=America/Denver"
@st.cache_data(ttl=600)
def get_weather():
    try:
        r = requests.get(wurl, timeout=10)
        r.raise_for_status()
        j = r.json()["current"]
    except requests.RequestException as e:
        st.error(f"Error fetching weather data: {e}")
        return pd.DataFrame()

    return pd.DataFrame([{"time": pd.to_datetime(j["time"]),
                          "temperature": j["temperature_2m"],
                          "wind": j["wind_speed_10m"]}])


# --- Auto Refresh Controls ---
st.subheader("🔁 Auto Refresh Settings")

# Let user choose how often to refresh (in seconds)
refresh_sec = st.slider("Refresh every (sec)", 10, 120, 30)

# Toggle to turn automatic refreshing on/off
auto_refresh = st.toggle("Enable auto-refresh", value=False)

if "weather_df" not in st.session_state or st.session_state["weather_df"].empty:
    st.session_state["weather_df"] = get_weather()
df = get_weather()
if not df.empty:
    if df["time"].iloc[0] != st.session_state["weather_df"]["time"].iloc[-1]:
        st.session_state["weather_df"] = pd.concat([st.session_state["weather_df"], df], ignore_index=True)

# Show current refresh time
st.caption(f"Last refreshed at: {time.strftime('%H:%M:%S')}")

st.subheader("Temperature Data")

st.dataframe(st.session_state["weather_df"], use_container_width=True)

fig = px.line(st.session_state["weather_df"], x="time", y="temperature", title="Temperature Over Time", labels={"time": "Time", "temperature": "Temperature (°C)"}, markers=True)
st.plotly_chart(fig, use_container_width=True)

# If auto-refresh is ON, wait and rerun the app
if auto_refresh:
    time.sleep(refresh_sec)
    get_weather.clear()
    st.rerun()