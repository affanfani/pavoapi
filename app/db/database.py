from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
#import psycopg2

from contextlib import contextmanager
from app.utils.exceptions import InternalException

from app.db.query import SoftDeleteQuery

from dotenv import load_dotenv
import os

load_dotenv()

session = None
DATABASE_URL_PORTAL = f"postgresql+psycopg2://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
enginePortal = create_engine(DATABASE_URL_PORTAL)
#enginePortal = create_engine(f"postgresql+psycopg2://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}")
print("[INFO]Connecting to database...")
print(f"enginePortal: {enginePortal}")
print(f"Using the following connection string: postgresql+psycopg2://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}")
SessionLocalPortal = sessionmaker(autocommit=False, autoflush=False, bind=enginePortal, query_cls=SoftDeleteQuery)
print("[INFO]SessionLocalPortal created...")

@contextmanager
def create_db_session():
    print("[INFO]Creating database session...")
    global session
    if not session:
        print("[INFO]Session not found, creating new session...")
        session = SessionLocalPortal()
    print("[INFO]Session created...")
        # todo: setup connection pooling properties
    print("[INFO]Returning session...")
    return session()

def session_scope():
    """Provide a transactional scope around a series of operations."""
    print("[INFO]Creating session scope...")
    session = SessionLocalPortal()

    print("[INFO]Session created...")
    
    try:
        yield session
        print("[INFO]Committing session...")
        session.commit()
        print("[INFO]Session committed...")
    except Exception as e:
        session.rollback()
        print(f"[INFO]Error during database operation: {e}")
        raise InternalException(f"[ERROR] Error during database operation: {e}")
    finally:
        print("[INFO]Closing session...")
        session.close()
        print("[INFO]Session closed...")
