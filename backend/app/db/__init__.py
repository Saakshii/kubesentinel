from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    if engine.dialect.name == "sqlite":
        with engine.begin() as connection:
            columns = {
                row[1] for row in connection.exec_driver_sql("PRAGMA table_info(investigations)").all()
            }
            migrations = {
                "alert_id": "ALTER TABLE investigations ADD COLUMN alert_id VARCHAR(300) NOT NULL DEFAULT 'unknown'",
                "investigation_mode": "ALTER TABLE investigations ADD COLUMN investigation_mode VARCHAR(50) NOT NULL DEFAULT 'rules'",
                "result_json": "ALTER TABLE investigations ADD COLUMN result_json TEXT NOT NULL DEFAULT '{}'",
                "simulated": "ALTER TABLE investigations ADD COLUMN simulated BOOLEAN NOT NULL DEFAULT 1",
            }
            for column, statement in migrations.items():
                if column not in columns:
                    connection.exec_driver_sql(statement)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
