import streamlit as st
import folium
import requests as rq
import pandas as pd
from streamlit_folium import st_folium
engine = "postgresql://postgres:postgres@localhost:5432/postgres"

df = pd.read_sql(sql="champ", con=engine)
api = "http://127.0.0.1:1428"
st.title("Модуль 4 API")

lat = st.text_area("Введите lat")
lon = st.text_area("Введите lon")
st.text(lat)
st.text(lon)
if st.button("Отправить"):

    if lat and lon:
        danger = rq.get(f"{api}/danger/{lat}&{lon}")
        fire_danger = rq.get(f"{api}/fire_danger/{lon}&{lon}")
        evac = rq.get(f"{api}/evacuation/{lat}&{lon}")

        st.text(f"""Результат: 
                Опасность учатка:  {danger}
                Опасность возникновения пожара на участке: {fire_danger}
                Сложность эвакуации на участке: {evac}""")

        m = folium.Map(location=(lat, lon))
        st_folium(m, height=500, width=500)
        xz = df[(df["lat"] == lat) & (df["lon"] == lon)]
        st.text(xz)
        name = xz["track"]
        mask = df["track"] == name
        new_df = df.loc[mask]
        coords = []
        for i in len(new_df):
            point = (df["lat"].iloc[i], df["lon"].iloc[i])
            coords.append(point)
        folium.PolyLine(coords)

st.text("""Для этого API графический интерфейс выполнен в виде веб-приложения, на основе библиотеки streamlit и streamlit-folium.
На главной странице есть два поля. В первое вводится latitude, во второе longitude. В итоге мы получаем ответ в виде текста на экране
Нажав на кнопку *отправить* программа выведет на экран данные полученные из API. Ниже будет представлена интерактивная карта с отрисованных маршрутом.
        """)   
        
