from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import boto3
#import psycopg2

from contextlib import contextmanager
from app.utils.exceptions import InternalException

from app.db.query import SoftDeleteQuery

from dotenv import load_dotenv
import os

load_dotenv()

print("[INFO]Setting up database environment...")

print("[DEBUG]Loading environment variables...database.py")
print(f"DB_USER: {os.environ.get('DB_USER')}")
print(f"DB_PASSWORD: {os.environ.get('DB_PASSWORD')}")
print(f"DB_HOST: {os.environ.get('DB_HOST')}")
print(f"DB_PORT: {os.environ.get('DB_PORT')}")
print(f"DB_NAME: {os.environ.get('DB_NAME')}")

PORTAL_DATABASE_URL = f"mysql+mysqldb://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/portal"
enginePortal = create_engine(
    PORTAL_DATABASE_URL,
    pool_recycle=3600,
    pool_pre_ping=True
)
SessionPortal = sessionmaker(autocommit=False, autoflush=False, bind=enginePortal, query_cls=SoftDeleteQuery)

PHOENIX_DATABASE_URL = f"mysql+mysqldb://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/phoenix"
enginePhoenix = create_engine(
    PHOENIX_DATABASE_URL,
    pool_recycle=3600,
    pool_pre_ping=True
)
SessionPhoenix = sessionmaker(autocommit=False, autoflush=False, bind=enginePhoenix, query_cls=SoftDeleteQuery)

# without the context manager which is used for Dependency Injection on routes
def session_scope():
    """Provide a transactional scope around a series of operations."""
    session = SessionPortal()

    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        print(f"[INFO]Error during database operation: {e} DB String used {PORTAL_DATABASE_URL}")
        raise
    finally:
        session.close()

# this one can be used anywhere else
@contextmanager
def session_scope_context():
    """Provide a transactional scope around a series of operations."""
    session = SessionPortal()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        print(f"Error during database operation: {e}")
        raise
    finally:
        session.close()

# without the context manager which is used for Dependency Injection on routes
def session_scope_phoenix():
    """Provide a transactional scope around a series of operations."""
    session = SessionPhoenix()

    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        print(f"[INFO]Error during database operation: {e} DB String used {PHOENIX_DATABASE_URL}")
        raise
    finally:
        session.close()

# this one can be used anywhere else
@contextmanager
def session_scope_context_phoenix():
    """Provide a transactional scope around a series of operations."""
    session = SessionPhoenix()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        print(f"Error during database operation: {e}")
        raise
    finally:
        session.close()
