from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from models import Champ
engine = create_async_engine("postgresql+asyncpg://postgres:postgres@localhost:5432/postgres")
new_session = async_sessionmaker(engine, expire_on_commit=False)

app = FastAPI()

@app.get("/")
async def root():
    return {"answer": "Вы находитесь в центральном Endpoint"}

@app.get("/fire/{lat}&{lon}")
async def get_fire(lat, lon):
    async with new_session() as session:
        pass