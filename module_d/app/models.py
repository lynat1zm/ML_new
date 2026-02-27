from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from datetime import datetime
class Model(DeclarativeBase):
    pass

class Champ(Model):
    __tablename__ = "champ"
    index: Mapped[int] = mapped_column(primary_key=True)
    track: Mapped[str]
    lat: Mapped[float]
    lon: Mapped[float]
    alt: Mapped[float]
    time: Mapped[datetime]
    region: Mapped[str]
    temperature: Mapped[int]
    steps: Mapped[float] # В БД почему то строка надо исправить
    enviroment: Mapped[str]
    objects: Mapped[str]
