#!/usr/bin/env python
# coding: utf-8

# # Модуль А

# ## 1.1 Зарузка данных

# In[1]:


import os
import pandas as pd
import geopandas as gpd
import requests as rq
import logging
import gpxpy
from shapely.geometry import box, LineString
import matplotlib.pyplot as plt
import contextily as ctx
import numpy as np
from datetime import datetime
import osmnx as ox
import random
from geopy.distance import geodesic
from sklearn.preprocessing import LabelEncoder


# Настраиваем logging так, чтобы логи сохранялись в отдельный файл

# In[2]:


logging.basicConfig(filename="../data/logs/logs.log", filemode="w", level=logging.INFO, force=True)


# Создаю engine для подключения к БД через SQLAlchemy

# In[3]:


engine = "postgresql://postgres:postgres@localhost:5432/postgres"


# Создаю датафрейм, для дальнейшей записи в него значений

# In[4]:


df = pd.DataFrame(columns=["track", "lat", "lon", "alt", "time", "region", "temperature", "steps", "enviroment", 'objects'])


# Список с предоставленными ссылками, так же дополнен моими ссылками

# In[5]:


urls = ["https://caucasia.ru/gpx/BNRDRZIM.gpx",
"https://caucasia.ru/gpx/PEOES98V.gpx",
"https://caucasia.ru/gpx/EYTUSZQ0.gpx",
"https://caucasia.ru/gpx/V5GR6Y93.gpx",
"https://caucasia.ru/gpx/5SNDMKDJ.gpx"
]


# Загружаем треки с помощью библиотеки requests

# In[6]:


for num, url in enumerate(urls):
    filename = f"track{num}.gpx"
    if filename in os.listdir("../data/gpx"):
        logging.info(f"Файл {filename} уже существует")
        print(f"Файл {filename} уже существует")
        continue
    response = rq.get(url)
    if response.status_code == 200:
        with open(f"../data/gpx/{filename}", "wb") as file:
            file.write(response.content)


# Функция превращающая gpx в png

# In[7]:


def gpx_to_png(filepath="../data/gpx", margin=0.020, df=df):
    lats, lons = [], []
    for file in os.listdir(filepath):
        with open(f"{filepath}/{file}", encoding="UTF-8") as f:
            gpx = gpxpy.parse(f)
        for track in gpx.tracks:
            for segment in track.segments:
                for point in segment.points:
                    lats.append(point.latitude)
                    lons.append(point.longitude)
                    df.loc[len(df)] = [file, point.latitude, point.longitude, point.elevation, point.time, None, None, None, None, None]
        if f"{file[:-4]}.png" in os.listdir('../data/img'):
            print(f"{file} уже сохранен в виде изображения")
            logging.info(f"{file} уже сохранен в виде изображения")
            continue
        else:
            bbox = box(min(lats) - margin,
                    min(lons) - margin,
                    max(lats) + margin,
                    max(lons) + margin)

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
        plt.savefig(f"../data/img/{filename[:-4]}.png", dpi=150, bbox_inches="tight", pad_inches=0)
        plt.close(fig)
    return df


# In[8]:


def save_region(lat, lon):
    headers = {"User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:147.0) Gecko/20100101 Firefox/147.0"}
    url = f"http://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=json"

    response = rq.get(url, headers=headers, timeout=100)
    if response.status_code == 200:
        data = response.json()
        address = data["address"]
        region = None
        if "county" in address:
            region = address["county"]
        elif "country" in address:
            region = address["country"]
        elif "city" in address:
            region = address['city']

        return region
    return None


# In[9]:


def temp(lat, lon, time):
    headers = {"User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:147.0) Gecko/20100101 Firefox/147.0"}

    url = f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date={time}&end_date={time}&hourly=temperature_2m"
    response = rq.get(url, headers=headers, timeout=10)
    data = response.json()

    return round(np.mean(data["hourly"]["temperature_2m"]))


# In[10]:


def enviroment_type(lat, lon):
    enviroment = []
    obj = []
    tags = {"natural": ["wood", "grassland", "peak", "water"],
            "highway": True,
            }
    types = ox.features_from_point((lat, lon), tags=tags, dist=10)
    if "highway" in types.columns:
        enviroment.append("Дорога")
        obj.append("Асфальтированная дорога")
    if "natural" in types.columns:
        if "wood" in types["natural"]:
            enviroment.append("Лес")
        elif "grassland" in types["natural"]:
            enviroment.append("Луг")

        elif "peak" in types["natural"]:
            enviroment.append("Горная местность")
            obj.append("Гора")
        elif "water" in types["natural"]:
            enviroment.append("Вода")
            obj.append("Водяной источник")
    return enviroment, obj


# In[11]:


def steps(point1, point2):
    dist = geodesic(point1, point2)
    return dist / 0.75


# Применяем функцию сохраняющую gpx в png, передавать параметры не надо, они статичные

# In[12]:


df = gpx_to_png()


# In[16]:


df


# In[15]:


for track in os.listdir("../data/gpx"):
    mask = df["track"] == track
    res_for_reg = df.loc[mask]
    reg = save_region(res_for_reg['lat'].iloc[0], res_for_reg["lon"].iloc[0])
    df.loc[mask, "region"] = reg


# In[ ]:


df.info()


# In[18]:


for track in os.listdir("../data/gpx"):
    temp_df = df.loc[mask]
    points = [(temp_df["lat"].iloc[0], temp_df["lon"].iloc[0])]
    time = temp_df["time"].iloc[0]
    time = time.date()
    for point in points:
        temperature = temp(point[0], point[1], time)
        df.loc[mask, "temperature"] = temperature



# In[ ]:


for track in os.listdir("../data/gpx"):
    mask = df["track"] == track
    env_df = df.loc[mask]
    env, obj = enviroment_type(env_df["lat"].iloc[0], env_df["lon"].iloc[0])
    step = steps((env_df["lat"].iloc[0], env_df["lon"].iloc[0]), (env_df["lat"].iloc[len(env_df) - 1], env_df["lon"].iloc[len(env_df) - 1]))
    df.loc[mask, "enviroment"] = str(env)
    df.loc[mask, "objects"] = str(obj)



# In[ ]:


df


# In[ ]:


df.to_sql(name="champ", con=engine)


# In[ ]:


df_corr = pd.read_sql(sql="champ", con=engine)


# In[ ]:


le = LabelEncoder()


# In[ ]:


df_corr["track"] = le.fit_transform(df_corr["track"])
df_corr["region"] = le.fit_transform(df_corr["region"])

