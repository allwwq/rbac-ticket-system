import os
from sqlalchemy import create_engine
from core import Service

engine = create_engine(os.environ["DATABASE_URL"],pool_pre_ping=True,hide_parameters=True)

def service():
    conn = engine.raw_connection()
    try:
        yield Service(conn,engine.dialect.name=="postgresql")
    finally:
        conn.rollback()
        conn.close()
