import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
import matplotlib.pyplot as plt
import pickle

engine = "postgresql://postgres:postgres@localhost:5432/postgres"

df = pd.read_sql(sql="champ_encoded", con=engine)
df.drop(columns="index", inplace=True)

x1 = df.drop(columns="danger")
y1 = df["danger"]
x2 = df.drop(columns="evac_difficult")
y2 = df["evac_difficult"]

x_train, x_test, y_train, y_test = train_test_split(x1, y1, test_size=0.3)
x2_train, x2_test, y2_train, y2_test = train_test_split(x2, y2, test_size=0.3)

fc1 = RandomForestClassifier()
fc2 = RandomForestClassifier()

fc1.fit(x_train, y_train)
fc2.fit(x2_train, y2_train)

with open("../data/models/danger.pkl", "wb") as f:
    pickle.dump(fc1, f)

with open("../data/models/evacuation.pkl", "wb") as file:
    pickle.dump(fc2, file)