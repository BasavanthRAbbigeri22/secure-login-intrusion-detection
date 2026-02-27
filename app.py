from flask import Flask, render_template, request, redirect, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import datetime

app = Flask(__name__)
app.secret_key = "secret123"


def get_db():
    return sqlite3.connect("database.db")


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        attempts INTEGER DEFAULT 0,
        locked INTEGER DEFAULT 0
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        status TEXT,
        time TEXT
    )
    """)

    conn.commit()
    conn.close()


init_db()


# LOGIN
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE username=?", (username,))
        user = cur.fetchone()

        if user:
            if user[4] == 1:
                return render_template("login.html", message="Account locked", category="error")

            if check_password_hash(user[2], password):
                cur.execute("UPDATE users SET attempts=0 WHERE username=?", (username,))
                cur.execute("INSERT INTO logs VALUES (NULL,?,?,?)",
                            (username, "SUCCESS", datetime.datetime.now()))
                conn.commit()
                conn.close()

                session["user"] = username
                return redirect("/dashboard")
            else:
                attempts = user[3] + 1
                locked = 1 if attempts >= 3 else 0

                cur.execute("UPDATE users SET attempts=?, locked=? WHERE username=?",
                            (attempts, locked, username))
                cur.execute("INSERT INTO logs VALUES (NULL,?,?,?)",
                            (username, "FAILED", datetime.datetime.now()))

                conn.commit()
                conn.close()

                return render_template("login.html",
                                       message=f"Invalid password ({attempts}/3)",
                                       category="error")

        return render_template("login.html", message="User not found", category="error")

    return render_template("login.html")


# REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])

        conn = get_db()
        cur = conn.cursor()

        try:
            cur.execute("INSERT INTO users (username,password) VALUES (?,?)",
                        (username, password))
            conn.commit()
            conn.close()
            return render_template("register.html", message="Registered successfully", category="success")
        except:
            conn.close()
            return render_template("register.html", message="Username exists", category="error")

    return render_template("register.html")


# DASHBOARD
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/login")
    return render_template("dashboard.html", user=session["user"])


# ADMIN LOGS
@app.route("/admin")
def admin():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM logs ORDER BY id DESC")
    logs = cur.fetchall()
    conn.close()
    return render_template("admin.html", logs=logs)


# LOGOUT
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login")


if __name__ == "__main__":
    app.run(debug=True)