import sqlite3
import os

# Define the path for the SQLite database file
# It will be created in the same directory as this script.
DATABASE = 'registrations.db'

def init_db():
    """
    Initializes the SQLite database by creating the 'registrations' table
    if it does not already exist.
    """
    conn = None # Initialize conn to None
    try:
        # Connect to the SQLite database. If the file doesn't exist, it will be created.
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()

        # Create the 'registrations' table
        # id: Primary key, auto-incrementing integer
        # name: Text, not null
        # email: Text, unique and not null (ensures each email can register only once)
        # roll_number: Text, not null
        # branch: Text, not null (e.g., CSE, ECE)
        # phone_number: Text, not null
        # year_of_study: Text, not null (e.g., 1st Year, 2nd Year)
        # timestamp: Text, stores the date and time of registration
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS registrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                roll_number TEXT NOT NULL,
                branch TEXT NOT NULL,
                phone_number TEXT NOT NULL,
                year_of_study TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        # Commit the changes to the database
        conn.commit()
        print("Database initialized successfully.")
    except sqlite3.Error as e:
        # Print any database errors that occur
        print(f"Database error: {e}")
    finally:
        # Ensure the connection is closed even if an error occurs
        if conn:
            conn.close()

if __name__ == '__main__':
    # This block runs only when database.py is executed directly
    # It will initialize the database when you run 'python database.py'
    init_db()
