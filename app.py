from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
import os
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv
import ssl # <--- IMPORTANT: Added this import for secure email connection

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
# Set a secret key for Flask sessions (needed for flash messages)
# In a real application, generate a strong random key: os.urandom(24)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'your_super_secret_key_here') # Use a strong key in .env!

# Database configuration
DATABASE = 'registrations.db'

# Email configuration (loaded from .env)
SENDER_EMAIL = os.getenv('SENDER_EMAIL')
SENDER_PASSWORD = os.getenv('SENDER_PASSWORD') # This should be an app password for Gmail
SMTP_SERVER = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
SMTP_PORT = int(os.getenv('SMTP_PORT', 587)) # 587 for TLS, 465 for SSL

# List of valid branches for the dropdown
BRANCHES = [
    "CSE", "AI&ML", "AI&DS", "CSIT", "CIC", "IT", "CSD", "CSBS",
    "ECE", "MECH", "EEE"
]

# List of valid years of study for the dropdown
YEARS_OF_STUDY = [
    "1st Year", "2nd Year", "3rd Year", "4th Year"
]

def get_db_connection():
    """
    Establishes a connection to the SQLite database.
    """
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row # Allows accessing columns by name
    return conn

def send_confirmation_email(recipient_email, name, roll_number, branch, year_of_study):
    """
    Sends a confirmation email to the registered user.
    Includes enhanced error logging for debugging.
    """
    if not SENDER_EMAIL or not SENDER_PASSWORD:
        print("ERROR: Email sender credentials (SENDER_EMAIL or SENDER_PASSWORD) not set in .env. Skipping email.")
        return False

    try:
        msg = MIMEText(f"""
        Dear {name},

        Thank you for registering for the AI Tools Workshop at Sagi Ramakrishnama Raju Engineering College!

        Here are your registration details:
        Name: {name}
        Roll Number: {roll_number}
        Branch: {branch}
        Year of Study: {year_of_study}

        We look forward to seeing you there!

        Best regards,
        Workshop Team
        Sagi Ramakrishnama Raju Engineering College
        """)
        msg['Subject'] = 'AI Tools Workshop Registration Confirmation'
        msg['From'] = SENDER_EMAIL
        msg['To'] = recipient_email

        # <--- IMPORTANT: Create a default SSL context for secure connection
        context = ssl.create_default_context()

        # Connect to the SMTP server and send the email
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            # Start TLS encryption using the secure context
            server.starttls(context=context) # <--- Using context here
            # Log in to the SMTP server
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            # Send the email
            server.send_message(msg)
        print(f"SUCCESS: Confirmation email sent to {recipient_email}")
        return True
    except smtplib.SMTPAuthenticationError as e:
        print(f"ERROR: SMTP Authentication Failed for {SENDER_EMAIL}. Check SENDER_PASSWORD (App Password for Gmail) in .env. Details: {e}")
        return False
    except smtplib.SMTPConnectError as e:
        print(f"ERROR: SMTP Connection Error. Could not connect to {SMTP_SERVER}:{SMTP_PORT}. Check server address, port, and network connectivity. Details: {e}")
        return False
    except smtplib.SMTPException as e:
        print(f"ERROR: An SMTP error occurred while sending email to {recipient_email}. Details: {e}")
        return False
    except Exception as e:
        print(f"ERROR: An unexpected error occurred while sending email to {recipient_email}. Details: {e}")
        return False

@app.route('/', methods=['GET'])
def index():
    """
    Renders the main registration form page.
    Passes branches and years of study to the template for dropdowns.
    """
    return render_template('index.html', branches=BRANCHES, years_of_study=YEARS_OF_STUDY)

@app.route('/register', methods=['POST'])
def register():
    """
    Handles the registration form submission.
    Validates data, saves to DB, and sends confirmation email.
    """
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        roll_number = request.form['roll_number']
        branch = request.form['branch']
        phone_number = request.form['phone_number']
        year_of_study = request.form['year_of_study']

        # Basic validation
        if not all([name, email, roll_number, branch, phone_number, year_of_study]):
            flash('All fields are required!', 'error')
            return redirect(url_for('index'))

        if branch not in BRANCHES:
            flash('Invalid branch selected!', 'error')
            return redirect(url_for('index'))

        if year_of_study not in YEARS_OF_STUDY:
            flash('Invalid year of study selected!', 'error')
            return redirect(url_for('index'))

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            # Insert data into the registrations table
            cursor.execute(
                "INSERT INTO registrations (name, email, roll_number, branch, phone_number, year_of_study) VALUES (?, ?, ?, ?, ?, ?)",
                (name, email, roll_number, branch, phone_number, year_of_study)
            )
            conn.commit()
            print(f"DEBUG: Registration data saved for {name} ({email})")

            # Send confirmation email
            email_sent_status = send_confirmation_email(email, name, roll_number, branch, year_of_study)

            if email_sent_status:
                flash('Registration successful! A confirmation email has been sent.', 'success')
            else:
                # If email sending failed, show a warning but still redirect to success page
                flash('Registration successful, but failed to send confirmation email. Please check your email settings and terminal for errors.', 'warning')

            return redirect(url_for('success'))
        except sqlite3.IntegrityError:
            # This error occurs if the email is already in the database (due to UNIQUE constraint)
            flash('This email is already registered for the workshop.', 'error')
            return redirect(url_for('index'))
        except Exception as e:
            # <--- IMPORTANT: Redirect back to index with error flash
            flash(f'An unexpected error occurred during registration: {e}', 'error')
            print(f"ERROR: Unexpected error during registration: {e}")
            return redirect(url_for('index')) # Redirect back to the form to show the error
        finally:
            conn.close()

@app.route('/success')
def success():
    """
    Renders the success page after successful registration.
    """
    return render_template('success.html')


@app.route('/reset', methods=['GET'])
def reset():
    """
    Resets the registrations table by deleting all entries.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM registrations") # Corrected syntax: FROM is optional but good practice
        conn.commit()
        flash("All registrations have been reset successfully.", 'success')
        return "Successful!"
    except Exception as e:
        flash(f'An error occurred during reset: {e}', 'error')
        print(f"ERROR: Error during reset: {e}")
        return "failed"
    finally:
        conn.close()

@app.route('/details', methods=['GET'])
def showDetails():
    """
    Fetches and displays all registered student details.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM registrations") # Corrected syntax: FROM is optional but good practice
        rows = cursor.fetchall()
        data = [dict(row) for row in rows] # Convert Row objects to dictionaries
        # conn.commit() # No commit needed for SELECT queries
        # return True # This line was unreachable and incorrect
        return data # Return the list of dictionaries
    except Exception as e:
        flash(f'An error occurred while fetching details: {e}', 'error')
        print(f"ERROR: Error fetching details: {e}")
        return []
    finally:
        conn.close()


if __name__ == '__main__':
    # Initialize the database when the app starts
    conn = None
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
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
        conn.commit()
        print("DEBUG: Database table ensured to exist on startup.")
    except sqlite3.Error as e:
        print(f"ERROR: Error ensuring database table on startup: {e}")
    finally:
        if conn:
            conn.close()

    # Run the Flask application in debug mode (for development)
    # In production, use a production-ready WSGI server like Gunicorn or uWSGI
    app.run(debug=True)
