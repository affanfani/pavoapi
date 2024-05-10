import os
import psycopg2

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
        try:
            conn = psycopg2.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                port=self.port,
                dbname=self.db_name
            )
            print("Connection to the database successful!")
            conn.close()
        except (psycopg2.Error, Exception) as error:
            print(f"Error connecting to the database: {error}")

# Usage instructions
#if __name__ == "__main__":
#    tester = DBConnectionTester()
#    tester.test_connection()