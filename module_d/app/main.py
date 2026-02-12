from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker
import pickle
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, Integer, String, Float

engine = "postgresql+psycopg2://postgres:postgres@localhost:5432/postgres"

class Base(DeclarativeBase):
    pass

class Champ(Base):
    __tablename__ = "champ"

    id = Column(Integer, primary_key=True, index=True)
    lat = Column(Float)
    lon = Column(Float)
    fire_danger = Column(Float)
    evacuation_dificult = Column(Float)
    danger = Column(Integer)


SessionLocal = sessionmaker(autoflush=False, bind=engine)
db = SessionLocal()
app = FastAPI()

app.get("/")
def hello():
    return {"answer": "Hello, welcome to my FastAPI :)"}

app.get("/danger/{lat}&{lon}")
def danger(lat, lon):
    dangers = db.query(Champ).filter(Champ.lat == lat) & (Champ.lon == lon).all()
    return {"dangers": dangers.danger}
    
app.get("/fire_danger/{lat}&{lon}")
def fire_danger(lat, lon):
    fire = db.query(Champ).filter(Champ.lat == lat) & (Champ.lon == lon).all()
    return {"fire": fire.fire_danger}

app.get("/evac/{lat}&{lon}")
def evac_diff(lat, lon):
    evac = db.query(Champ).filter(Champ.lat == lat) & (Champ.lon == lon).all()
    return {"evacuation-difficult": evac.evacuation_dificult}