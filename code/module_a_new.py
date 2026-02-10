#!/usr/bin/env python
# coding: utf-8

# # Модуль А

# Импортируем необходимые библиотеки

# In[21]:


import pandas as pd
import requests as rq
import os
import gpxpy
from shapely.geometry import box, LineString
import folium
import geopandas as gpd
import matplotlib.pyplot as plt
import contextily as ctx
import numpy as np
from datetime import datetime
import osmnx as ox
from geopy.distance import geodesic
import seaborn as sns
from PIL import Image, ImageEnhance
from random import randint, uniform
from scipy import stats
from sklearn.preprocessing import LabelEncoder
import pickle
import logging


# In[22]:


logging.basicConfig(filename="logs.log", filemode="w", level=logging.INFO, force=True)
logging.info("test")


# Создаем список со ссылками на треки

# In[23]:


urls = ["https://caucasia.ru/gpx/8EWQAV62.gpx",
"https://caucasia.ru/gpx/CPOQQN9R.gpx",
]


# Создадим переменную для подключения к БД через SQLAlchemy

# In[24]:


engine = "postgresql://user:test@localhost:5430/metabase"


# Создадим датафрейм с нужными колонками для дальнейшего сохранения записей

# In[25]:


df = pd.DataFrame(columns=["track", "time", "lat", "lon", "alt", "region", "temperature", "terrain_type", "objects", "season"])


# Проходимся циклом по списку ссылок и сохраняем все треки

# In[26]:


filepath = "../data/gpx"
os.makedirs(filepath, exist_ok=True)
for num, url in enumerate(urls):
    response = rq.get(url)
    if response.status_code == 200:
        with open(f"{filepath}/track{num}.gpx", "wb") as f:
            f.write(response.content)
        print(f"Файл загружен: {url}")
        logging.info(f"Файл загружен: {url}")


# Ниже написана функция которая принимает датафрейм, и по данным из этого датафрейма строит изображение карты местности, и маршрут.

# In[27]:


def gpx_to_png(df: pd.DataFrame, margin=0.02) -> pd.DataFrame:
    img_path = "../data/img"
    os.makedirs(img_path, exist_ok=True)

    for i in os.listdir("../data/gpx"):
        png_name = f"{i[:-4]}.png"
        with open(f"../data/gpx/{i}", encoding="UTF-8") as f:
            gpx = gpxpy.parse(f)
        lats, lons = [], []
        for track in gpx.tracks:
            for segment in track.segments:
                for point in segment.points:
                    lats.append(point.latitude)
                    lons.append(point.longitude)
                    df.loc[len(df)] = [i, point.time, point.latitude, point.longitude, point.elevation, None, None, None, None, None]

        bbox = box(
                min(lons) - margin,
                min(lats) - margin,
                max(lons) + margin,
                max(lats) + margin
            )

        track_line = LineString(zip(lons, lats))

        gdf_bbox = gpd.GeoDataFrame(geometry=[bbox], crs="EPSG:4326")
        gdf_bbox_web = gdf_bbox.to_crs(epsg=3857)

        gdf_track = gpd.GeoDataFrame(geometry=[track_line], crs="EPSG:4326")
        gdf_track_web = gdf_track.to_crs(epsg=3857)

        fig, ax = plt.subplots(figsize=(10, 8))
        gdf_bbox_web.plot(ax=ax, alpha=0)
        gdf_track_web.plot(ax=ax, color="red", linewidth=2)

        ctx.add_basemap(ax, crs=gdf_bbox_web.crs, source=ctx.providers.OpenStreetMap.Mapnik)

        ax.set_axis_off()
        plt.savefig(f"{img_path}/{png_name}", dpi=150, bbox_inches="tight", pad_inches=0)
        plt.close(fig)



    return df


# Функция которая обращается к API Nominatium, и возвращает регион

# In[28]:


def search_region(lat: float, lon: float) -> str:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/87.0.4280.88 Safari/537.36"}
    url = f"https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=json"
    try:
        response = rq.get(url,headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            addres = data["address"]
            if "county" in addres:
                region = addres["county"]
            elif "state" in addres:
                region = addres["state"]
            elif "country" in addres:
                region = addres["country"]
            else:
                region = "unknown"

            return region
    except Exception as e:
        print(f"Возникла ошибка при обращении к API Nominatium: {e}")



# Подобная региону функция, ищет историческую погоду благодаря обращению к API OpenMeteo

# In[29]:


def weather(lat, lon, date):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/87.0.4280.88 Safari/537.36"}
    url = f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date={date}&end_date={date}&hourly=temperature_2m"
    try:
        response = rq.get(url, headers=headers)
        if response.status_code == 200:
            data = response.json()
            if data["hourly"]["temperature_2m"]:
                temp = data["hourly"]["temperature_2m"]
            else:
                temp = None
        return round(sum(temp) / len(temp), 1)
    except Exception as e:
        print(f"Возникла ошибка с API openmeteo: {e}")
        return None


# Далее, с помощью библиотеки OSMNX нахожу тип местности на определенных координатах.

# In[30]:


def get_terrain_type(lat, lon, radius=500):
    ox.settings.overpass_endpoint = "https://overpass.private.coffee/api/interpreter"
    tags = {"landuse": True, "natural": True}
    gdf = ox.features_from_point((lat, lon), tags=tags, dist=radius)

    if gdf.empty:
        return "равнина"

    values = set(gdf.get("landuse", [])) | set(gdf.get("natural", []))

    if "forest" in values or "wood" in values:
        return "лес"
    if {"mountain", "peak", "ridge"} & values:
        return "горы"

    return "равнина"


# Здесь вторая часть прошлой функции, только в этот раз она ищет не тип местности, а объекты в радиусе 500 метров от точки.

# In[31]:


def get_objects_around(lat, lon, radius=500):
    ox.settings.overpass_endpoint = "https://overpass.private.coffee/api/interpreter"
    tags = {
        "waterway": True,
        "natural": True,
        "place": True
    }

    try:
        gdf = ox.features_from_point(
            (lat, lon),
            tags=tags,
            dist=radius
        )
    except Exception as e:
        return []

    objects = []

    for _, row in gdf.iterrows():
        if row.get("waterway") == "river" and "река" not in objects:
            objects.append("река")

        if row.get("natural") in ("peak", "mountain") and "гора" not in objects:
            objects.append("гора")

        if row.get("place") in ("city", "town", "village") and "город" not in objects:
            objects.append("город")

    return objects


# Функция принимающая в себя список с точками, и возвращающая список точек которые находятся на расстоянии 500 метров друг от друга.

# In[32]:


def split_by_500m(points):
    result = [points[0]]

    for a, b in zip(points, points[1:]):
        dist = geodesic(a, b).meters
        n = int(dist // 500)

        for i in range(1, n + 1):
            lat = a[0] + (b[0] - a[0]) * i / (n + 1)
            lon = a[1] + (b[1] - a[1]) * i / (n + 1)
            result.append((lat, lon))

        result.append(b)

    return result


# Функция определяющая нормальсть распределения данных, принимает в себя датафрейм. (ТОЛЬКО ЧИСЛОВЫЕ ТИПЫ ДАННЫХ)

# In[33]:


def norm_or_not(df):
    for i in df.columns:
        fig, axes = plt.subplots(nrows=1, ncols=2, figsize=(10,5))
        sns.kdeplot(data=df, x=i, common_norm=False, ax=axes[0])

        (mu, sigma) = stats.norm.fit(df[i])  
        print( '\n mu = {:.2f} and sigma = {:.2f}\n'.format(mu, sigma)) 
        res = stats.probplot(df[i], plot=plt) 
        plt.title(i)
        plt.savefig(f"../data/graphs/{i}.png")
        logging.info(f"График сохранен по пути ../data/graphs")
        plt.show()


# Аугментация данных, изменения яркости, контрастности, угла поворота изображения.

# In[34]:


def data_augmentation(images_path: str):
    for filename in os.listdir(images_path):
        if filename.lower().endswith(".png") and not any(word in filename for word in ["rotated", "contrasted", "brightness"]):
            img = Image.open(f"{images_path}/{filename}")
            rotated_img = img.rotate(randint(10, 60))
            rotated_img.save(f"{images_path}/rotated_{filename}")
            contrasted_img = ImageEnhance.Contrast(img).enhance(randint(2, 4))
            contrasted_img.save(f"{images_path}/contrasted_{filename}")
            brightness_img = ImageEnhance.Brightness(img).enhance(uniform(1.2, 1.6))                
            brightness_img.save(f"{images_path}/brightness_{filename}")      


# Вызываем функцию, которая сделает картинки по трекам

# In[35]:


df = gpx_to_png(df)
logging.info("Изображения треков сохранены по пути ../data/img")


# Здесь с помощью цикла применяем функции парсинга погоды, и парсинга региона, полученные значения записываем в датафрейм, дабы снизить количество запросов используем интерполирование

# In[ ]:


for track in os.listdir("../data/gpx"):
    temp = []
    points = []
    reg_df = df.loc[df["track"] == track]
    region = search_region(reg_df["lat"].iloc[0], reg_df["lon"].iloc[0])
    df.loc[df["track"] == track, "region"] = region   
    logging.info(f"Регион сохранен и записан для трека {track}")
    points.append((reg_df["lat"].iloc[0], reg_df["lon"].iloc[0]))
    points.append((reg_df["lat"].iloc[len(reg_df) // 2], reg_df["lon"].iloc[len(reg_df) // 2]))
    points.append((reg_df["lat"].iloc[-1], reg_df["lon"].iloc[-1]))
    dates = reg_df["time"].iloc[0]
    dates_format = dates.strftime('%Y-%m-%d')
    for point in points:
        temperature = weather(lat=point[0], lon=point[1], date=dates_format)
        temp.append(temperature)
    try:
        df.loc[df["track"] == track, "terrain_type"] = get_terrain_type(point[0], point[1])
    except Exception as e:
        df.loc[df["track"] == track, "terrain_type"] = "unknown"
    logging.info(f"Тип местности успешно сохранен и записан для трека {track}")
    df.loc[df[df["track"] == track].index[0], "temperature"] = temp[0]
    df.loc[df[df["track"] == track].index[len(reg_df) // 2], "temperature"] = temp[1]
    df.loc[df[df["track"] == track].index[-1], "temperature"] = temp[2]
    df["temperature"] = pd.to_numeric(df["temperature"], errors='coerce')
    df.loc[df["track"] == track, "temperature"] = (df.loc[df["track"] == track, "temperature"].interpolate(method="linear"))
    logging.info(f"Температура сохранена и записана для трека {track}")
    if reg_df["time"].iloc[0].month in [12, 1, 2]:
        season = "Зима"
    elif reg_df["time"].iloc[0].month in [3, 4, 5]:
        season = "Весна"
    elif reg_df["time"].iloc[0].month in [6, 7, 8]:
        season = "Лето"
    else:
        season = "Осень"
    df.loc[df["track"] == track, "season"] = season


# Здесь так же с помощью цикла и функций парсинга типа местности и объектов получаем нужные нам данные, и сохраняем их в датафрейм. 

# In[ ]:


# file_path = "../data/gpx"
# points = []
# for i in os.listdir(file_path):
#     with open(f"{filepath}/{i}") as file:
#         gpx = gpxpy.parse(file)

#     for track in gpx.tracks:
#         for segment in track.segments:
#             for point in segment.points:
#                 points.append((point.latitude, point.latitude))

#     result = split_by_500m(points)

#     for point in result:
#         objects = get_objects_around(point[0], point[1])
#         df.loc[(df["lat"] == point[0]) & (df["lon"] == point[1])] = ",".join(objects)
#     logging.info(f"Ключевые объекты найдены и сохранены для {i}")


# КИРИЛЛ Я ЭТО СДЕЛАЛ ПОТОМУ ЧТО ЩАС ТОГО ВСЕ ЖДАТЬ 30 МИНУТ ПОКА ВСЕ ОБЪЕКТЫ СОХРАНЯТЬСЯ, ЭТО ДЛЯ ПРИМЕРА КРЧ

# In[ ]:


df["objects"] = "test"


# In[ ]:


df


# Сохраняем все данные в базу данных, в таблицу которую легко будет просматривать и анализировать человеку, без закодированных данных.

# In[ ]:


df.to_sql(name="champ", con="postgresql://user:test@localhost:5432/metabase", schema="public", if_exists='replace')
logging.info(f"Данные сохранены в таблицу champ")


# Создаем новый датафрейм, для создания матрицы корреляции и определения нормальности.

# In[ ]:


df_corr = df.copy()


# In[ ]:


le = LabelEncoder()


# С помощью энкодера кодируем объекты в числовые типы данных

# In[ ]:


df_corr['track'] = le.fit_transform(df_corr['track'])
df_corr['terrain_type'] = le.fit_transform(df_corr['terrain_type'])
df_corr['objects'] = le.fit_transform(df_corr['objects'])
df_corr['region'] = le.fit_transform(df_corr['region'])
df_corr['season'] = le.fit_transform(df_corr['season'])


# Создаем матрицу корреляции

# In[ ]:


corr_matrix = df_corr.corr()


# In[ ]:


os.makedirs("../data/graphs", exist_ok=True)
plt.figure(figsize=(8, 6))
sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', fmt=".2f", linewidths=.5)
plt.title('Матрица корреляции')
plt.savefig("../data/graphs/corr_matrix.png")
logging.info(f"Матрица корреляции сохранена по пути ../data/graphs/corr_matrix.png")
plt.show()


# Создаем энкодер, пригодится в модуле Б

# In[ ]:


with open("../data/encoder.pkl", "wb") as enc:
    pickle.dump(file=enc, obj=le)


# Проверяем нормальность данных

# In[ ]:


norm_or_not(df_corr.drop(columns=["time"]))


# Сохраняем полученные данные в отдельную таблицу, для дальнейшего использования.

# In[ ]:


df_corr.to_sql(name="champ_encoded", con="postgresql://user:test@localhost:5432/metabase", schema="public", if_exists='replace')


# Производим аугментацию данных

# In[ ]:


data_augmentation("../data/img")


# - При увеличении яркости изображения увеличивается яркость маршрута, но ухудшается распознавание остальных деталей.
# - Контрастность дает идеальный результат, улучшается распознование типа местности.
# - Поворот почти ничего не дает в плане распознования.
