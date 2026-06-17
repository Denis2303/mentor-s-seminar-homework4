import time
from sqlalchemy import create_engine, text
from config import DB_URL


def get_engine():
    return create_engine(DB_URL)


def wait_db():
    engine = get_engine()
    for i in range(30):
        try:
            with engine.connect() as conn:
                conn.execute(text("select 1"))
            return engine
        except Exception:
            time.sleep(2)
    raise RuntimeError("db not ready")
