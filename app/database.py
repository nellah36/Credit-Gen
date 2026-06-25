from sqlalchemy import create_engine, inspect, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings
import logging

logger = logging.getLogger(__name__)

engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def _migrate_trust_scores_table() -> None:
    """Add hybrid-scoring columns to existing SQLite databases."""
    inspector = inspect(engine)
    if "trust_scores" not in inspector.get_table_names():
        return

    existing = {col["name"] for col in inspector.get_columns("trust_scores")}
    additions = {
        "base_score": "INTEGER",
        "score_band": "VARCHAR",
        "score_breakdown": "JSON",
        "message": "VARCHAR",
    }

    with engine.begin() as conn:
        for column, col_type in additions.items():
            if column not in existing:
                conn.execute(text(f"ALTER TABLE trust_scores ADD COLUMN {column} {col_type}"))
                logger.info("Migrated trust_scores: added column %s", column)


def init_db() -> None:
    """Create tables and apply lightweight schema migrations."""
    Base.metadata.create_all(bind=engine)
    _migrate_trust_scores_table()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
