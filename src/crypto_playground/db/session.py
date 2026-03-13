from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from crypto_playground.core.settings import DB_PATH
from crypto_playground.db.models import Base


def get_engine():
    return create_engine(f"sqlite:///{DB_PATH}", future=True)


def init_db():
    engine = get_engine()
    Base.metadata.create_all(engine)
    return engine


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=get_engine())
