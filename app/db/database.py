from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from contextlib import contextmanager
from app.utils.exceptions import InternalException

from app.db.query import SoftDeleteQuery

from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL_PORTAL = f"postgresql://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
enginePortal = create_engine(DATABASE_URL_PORTAL)
SessionLocalPortal = sessionmaker(autocommit=False, autoflush=False, bind=enginePortal, query_cls=SoftDeleteQuery)

@contextmanager
def session_scope():
    """Provide a transactional scope around a series of operations."""
    session = SessionLocalPortal()
    
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        print(f"Error during database operation: {e}")
        raise
    finally:
        session.close()