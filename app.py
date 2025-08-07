import streamlit as st
import pandas as pd
import requests
import altair as alt
from datetime import datetime

st.title("CHMI Open Data Viewer")

@st.cache_data
def get_station_metadata():
    """Fetches station metadata from the CHMI open data portal."""
    url = "https://opendata.chmi.cz/meteorology/climate/now/metadata/meta1-20250807.json"
    response = requests.get(url)
    data = response.json()
    df = pd.DataFrame(data['data']['values'], columns=data['data']['header'])
    df = df.rename(columns={'GEOGR2': 'lat', 'GEOGR1': 'lon'})
    df['lat'] = pd.to_numeric(df['lat'])
    df['lon'] = pd.to_numeric(df['lon'])
    return df

@st.cache_data
def get_station_data(station_id, date):
    """Fetches measurement data for a given station and date."""
    date_str = date.strftime('%Y%m%d')
    # For now, we'll only fetch 10-minute data.
    url = f"https://opendata.chmi.cz/meteorology/climate/now/data/10m-{station_id}-{date_str}.json"
    try:
        response = requests.get(url)
        response.raise_for_status()  # Raise an exception for bad status codes
        data = response.json()
        if not data['data']['values']:
            return pd.DataFrame()
        df = pd.DataFrame(data['data']['values'], columns=data['data']['header'])
        df['DT'] = pd.to_datetime(df['DT'])
        df['VAL'] = pd.to_numeric(df['VAL'], errors='coerce')
        return df
    except requests.exceptions.RequestException as e:
        st.error(f"Error fetching data: {e}")
        return pd.DataFrame()
    except (ValueError, KeyError) as e:
        st.error(f"Error parsing data: {e}")
        return pd.DataFrame()


station_metadata = get_station_metadata()

st.header("Stations Map")
st.map(station_metadata)

st.header("Historical Data")
station_name = st.selectbox("Select a station", station_metadata['FULL_NAME'])

if station_name:
    station_id = station_metadata[station_metadata['FULL_NAME'] == station_name]['WSI'].iloc[0]

    date = st.date_input("Select a date", datetime.today())

    if date:
        st.write(f"Fetching data for station: {station_name} ({station_id}) for date: {date}")
        station_data = get_station_data(station_id, date)

        if not station_data.empty:
            st.write("### Raw Data")
            st.write(station_data)

            st.write("### Temperature Chart")
            temp_data = station_data[station_data['ELEMENT'] == 'T']
            if not temp_data.empty:
                chart = alt.Chart(temp_data).mark_line().encode(
                    x=alt.X('DT:T', title='Time'),
                    y=alt.Y('VAL:Q', title='Temperature (°C)')
                ).properties(
                    title='Temperature over time'
                )
                st.altair_chart(chart, use_container_width=True)
            else:
                st.write("No temperature data available for the selected date.")
        else:
            st.write("No data found for the selected station and date.")
