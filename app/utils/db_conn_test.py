import os
import psycopg2
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import sessionmaker
from ..db.query import SoftDeleteQuery

class DBConnectionTester:
    def __init__(self):
        self.host = os.environ.get('DB_HOST')
        self.user = os.environ.get('DB_USER')
        self.password = os.environ.get('DB_PASSWORD')
        self.port = os.environ.get('DB_PORT')
        self.db_name = os.environ.get('DB_NAME')

        # Print the environment variables for debugging
        print(f"DB_HOST: {self.host}")
        print(f"DB_USER: {self.user}")
        print(f"DB_PASSWORD: {self.password}")
        print(f"DB_PORT: {self.port}")
        print(f"DB_NAME: {self.db_name}")

    def test_connection(self):
        print("Start test...")
        try:
            print("Connecting to the database...")
            db_url = f"postgresql+psycopg2://{self.user}:{self.password}@{self.host}:{self.port}/{self.db_name}"
            print(f"Using the following connection string: {db_url}")
            enginePortal = create_engine(db_url)
            print("Engine created successfully!")
            SessionLocalPortal = sessionmaker(autocommit=False, autoflush=False, bind=enginePortal, query_cls=SoftDeleteQuery)
            print("SessionLocalPortal created successfully!")
            session = SessionLocalPortal()
            print("Database connection established successfully! YAY!")
            try:
                print(f"yield session {session}")
                yield session
                print(f"commit")
                session.commit()
            except Exception as e:
                session.rollback()
                print(f"Error: {e}")
                raise
            finally:
                session.close()

        except  Exception as error:
            print(f"Error connecting to the database: {error}")

# Usage instructions
#if __name__ == "__main__":
#    tester = DBConnectionTester()
#    tester.test_connection()
