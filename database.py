from environs import Env
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

env = Env()
env.read_env()

DATABASE_URL = env("DATABASE_URL")

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


class Base(DeclarativeBase):
    pass

def get_db():
    with SessionLocal() as db:
        yield db