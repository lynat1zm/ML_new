from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession


uri = "postgresql+asyncpg://user:test@localhost:5430/metabase"
engine = create_async_engine(uri)
async_session = async_sessionmaker(engine, expire_on_commit=False)

async def get_db():
    async with async_session() as session:
        yield session