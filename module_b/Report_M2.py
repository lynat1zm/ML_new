#!/usr/bin/env python
# coding: utf-8

# Доделываю первый модуль

# In[137]:


import pandas as pd
import os
from datetime import datetime
from sklearn.preprocessing import LabelEncoder
import random
import numpy as np
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans


# In[138]:


engine = "postgresql://postgres:postgres@localhost:5432/postgres"


# In[139]:


df = pd.read_sql(sql="champ", con=engine)


# In[140]:


df.info()


# In[141]:


for track in os.listdir("../data/gpx"):
    mask = df["track"] == track
    season_df = df.loc[mask]
    dates = season_df["time"].iloc[0]
    mon = dates.month
    if mon in [12, 1, 2]:
        df.loc[mask, "season"] = "Зима"
    elif mon in [3, 4, 5]:
        df.loc[mask, "season"] = "Весна"
    elif mon in [6, 7, 8]:
        df.loc[mask, "season"] = "Лето"
    else:
        df.loc[mask, "season"] = "Осень"


# In[142]:


enviroments = ["лес", "дорога", "луг", "горная местность"]
key_obj = ["гора", "водоем", "деревья"]


# In[143]:


df["enviroment"] = [random.choice(enviroments) for _ in range(len(df))]
df["objects"] = [random.choice(key_obj) for _ in range(len(df))]


# In[144]:


df.drop(columns=["index"], inplace=True)


# In[145]:


df.to_sql(name="champ", con=engine, if_exists="replace")


# # Начало модуля 2

# Создаем энкодер для кодирования датафрейма

# In[146]:


le = LabelEncoder()


# Создаем отдельный датафрейм под кодировку

# In[147]:


df_corr = df.copy()


# In[148]:


df_corr.drop(columns="time", inplace=True)


# С помощью энкодера кодирую текстовые строки в числовые значения

# In[149]:


df_corr["track"] = le.fit_transform(df_corr["track"])
df_corr["region"] = le.fit_transform(df_corr["region"])
df_corr["enviroment"] = le.fit_transform(df_corr["enviroment"])
df_corr["objects"] = le.fit_transform(df_corr["objects"])
df_corr["season"] = le.fit_transform(df_corr["season"])


# Сохраняю закодированные данные в отдельный датафрейм

# In[150]:


df_corr.to_sql(name="champ_encoded", con=engine, if_exists="replace")


# Функция подсчитывающая опасность пожара

# In[151]:


def fire_danger(temp, season, enviroment, obj):
    temp_val = min(max((temp - 10) / 30, 0), 1)
    season_val = {"Зима": 0.1, "Лето": 1.0, "Осень": 0.5, "Весна": 0.5}
    season_res = season_val.get(season, 0.5)
    forest_val = 1.2 if enviroment == "лес" else 1.0
    water_val = 0.3 if obj == "водоем" else 1.0

    risk = (temp_val * 0.6 + season_res * 0.4) * forest_val * water_val
    return risk


# Функция подсчитывающая сложность эвакуации

# In[157]:


def evacuation_dificult(temp, season, enviroment, obj):
    temp_val = 1.0 if temp < -10 else 0.3
    season_val = {"Зима": 1.0, "Лето": 0.1, "Осень": 0.5, "Весна": 0.5}
    season_res = season_val.get(season, 0.5)
    forest_val = 1.2 if enviroment == "лес" else 0.5
    water_val = 0.5 if obj == "водоем" else 0.3

    risk = (temp_val * 0.6 + season_res * 0.4) * forest_val * water_val
    return risk


# Проходимся циклом по всему датафрейму и забираем себе нужные знчения, после записывем их по индесу в датафрейм

# In[158]:


for i in range(len(df)):
    temp = df["temperature"].iloc[i]
    season = df["season"].iloc[i]
    enviroment = df["enviroment"].iloc[i]
    obj = df["objects"].iloc[i]
    fire = fire_danger(temp, season, enviroment, obj)
    evac = evacuation_dificult(temp, season, enviroment, obj)
    df.loc[i, 'fire_danger'] = fire
    df.loc[i, 'evacuation-dificult'] = evac


# In[169]:


df


# In[170]:


k_means = KMeans(n_clusters=4)
x = df[["fire_danger", "evacuation-dificult"]]
k_means.fit(x)


# In[171]:


labels = k_means.labels_


# In[ ]:


plt.scatter(x.iloc[:, 0], x.iloc[:, 1], c=labels, s=50, cmap='viridis')
plt.title("Результаты кластеризации методом k-средних")
plt.xlabel("Признак 1")
plt.ylabel("Признак 2")
plt.show()
plt.savefig("../data/other_img/k_means.png")

