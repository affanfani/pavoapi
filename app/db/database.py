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

DATABASE_URL = f"mysql+mysqldb://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
print(f"[INFO]Database URL portal: {DATABASE_URL}")
enginePortal = create_engine(DATABASE_URL)
print(f"[INFO]Connecting to database... {DATABASE_URL}")
print(f"enginePortal: {enginePortal}")
print(f"Using the following connection string: mysql+pymysql://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}")
print(f"[DEBUG] Database URL portal string: {DATABASE_URL}") 
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=enginePortal, query_cls=SoftDeleteQuery)
print("[INFO]SessionLocalPortal created...")

# without the context manager which is used for Dependency Injection on routes
def session_scope():
    """Provide a transactional scope around a series of operations."""
    print("[INFO]Creating session scope...")
    session = SessionLocal()

    print("[INFO]Session created...")
    
    try:
        yield session
        print("[INFO]Committing session...")
        session.commit()
        print("[INFO]Session committed...")
    except Exception as e:
        session.rollback()
        print(f"[INFO]Error during database operation: {e} DB String used {DATABASE_URL}")
        raise
    finally:
        print("[INFO]Closing session...")
        session.close()
        print("[INFO]Session closed...")

# this one can be used anywhere else
@contextmanager
def session_scope_context():
    """Provide a transactional scope around a series of operations."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        print(f"Error during database operation: {e}")
        raise
    finally:
        session.close()
