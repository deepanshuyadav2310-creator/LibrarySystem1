from flask import Flask, render_template, request, redirect, url_for, session
from flask_cors import CORS
import mysql.connector
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = "supersecretkey"
CORS(app)

# Database connection (use Railway environment variables)
db = mysql.connector.connect(
    host=os.environ.get("MYSQLHOST", "containers-us-west-12.railway.app"),
    user=os.environ.get("MYSQLUSER", "root"),
    password=os.environ.get("MYSQLPASSWORD", "yourpassword"),
    database=os.environ.get("MYSQLDATABASE", "railway")
)
cursor = db.cursor(dictionary=True)


# Home Page
@app.route('/')
def home():
    return render_template('login.html')


# Login (auto-register if new user)
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        cursor.execute("SELECT * FROM users WHERE email=%s AND password=%s", (email, password))
        user = cursor.fetchone()

        if not user:
            # Register new user
            cursor.execute("INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
                           (email.split('@')[0], email, password))
            db.commit()
            cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
            user = cursor.fetchone()

        session['user_id'] = user['id']
        session['name'] = user['name']
        return redirect(url_for('dashboard'))

    return render_template('login.html')


# Dashboard
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cursor.execute("SELECT * FROM books")
    books = cursor.fetchall()
    return render_template('dashboard.html', name=session['name'], books=books)


# Add Book
@app.route('/add_book', methods=['GET', 'POST'])
def add_book():
    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        genre = request.form['genre']
        total_copies = int(request.form['total_copies'])
        cursor.execute(
            "INSERT INTO books (title, author, genre, total_copies, available_copies) VALUES (%s, %s, %s, %s, %s)",
            (title, author, genre, total_copies, total_copies)
        )
        db.commit()
        return redirect(url_for('dashboard'))
    return render_template('add_book.html')


# Issue Book
@app.route('/issue/<int:book_id>')
def issue(book_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    cursor.execute("INSERT INTO issued_books (user_id, book_id, issue_date) VALUES (%s, %s, %s)",
                   (user_id, book_id, datetime.now()))
    cursor.execute("UPDATE books SET available_copies = available_copies - 1 WHERE id=%s", (book_id,))
    db.commit()
    return redirect(url_for('issued_books'))


# Show Issued Books
@app.route('/issued_books')
def issued_books():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cursor.execute("""
        SELECT i.id, b.title, b.author, i.issue_date
        FROM issued_books i
        JOIN books b ON i.book_id = b.id
        WHERE i.user_id = %s
    """, (session['user_id'],))
    issued = cursor.fetchall()
    return render_template('issued_books.html', issued=issued)


# Return Book
@app.route('/return/<int:issue_id>')
def return_book(issue_id):
    cursor.execute("SELECT * FROM issued_books WHERE id=%s", (issue_id,))
    issue = cursor.fetchone()
    if issue:
        cursor.execute("UPDATE issued_books SET return_date=%s WHERE id=%s", (datetime.now(), issue_id))
        cursor.execute("UPDATE books SET available_copies = available_copies + 1 WHERE id=%s", (issue['book_id'],))
        db.commit()
    return redirect(url_for('issued_books'))


# User History
@app.route('/user_history')
def user_history():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cursor.execute("""
        SELECT b.title, b.author, i.issue_date, i.return_date
        FROM issued_books i
        JOIN books b ON i.book_id = b.id
        WHERE i.user_id = %s
    """, (session['user_id'],))
    history = cursor.fetchall()
    return render_template('user_history.html', history=history)


# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# For Railway
app = app
