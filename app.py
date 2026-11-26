from flask import Flask, request, jsonify, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import secrets
import uuid
import os
import time
import math
from sky_id import generate_sky_id
app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "skyrise.db")

app.config["SECRET_KEY"] = os.environ.get(
    "SKYRISE_SECRET_KEY",
    secrets.token_hex(32)
)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = get_db()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_id TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            coins INTEGER DEFAULT 1000,
            total_games INTEGER DEFAULT 0,
            total_wins INTEGER DEFAULT 0,
            sky_id TEXT UNIQUE
        )
    """)

    columns = [
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(users)"
        ).fetchall()
    ]

    if "coins" not in columns:
        connection.execute(
            "ALTER TABLE users ADD COLUMN coins INTEGER DEFAULT 1000"
        )

    if "total_games" not in columns:
        connection.execute(
            "ALTER TABLE users ADD COLUMN total_games INTEGER DEFAULT 0"
        )

    if "total_wins" not in columns:
        connection.execute(
            "ALTER TABLE users ADD COLUMN total_wins INTEGER DEFAULT 0"
        )
    if "sky_id" not in columns:
        connection.execute(
            "ALTER TABLE users ADD COLUMN sky_id TEXT"
        )

    players = connection.execute(
        "SELECT id FROM users WHERE sky_id IS NULL OR sky_id = ''"
    ).fetchall()

    for player in players:
        new_id = generate_sky_id()

        while connection.execute(
            "SELECT id FROM users WHERE sky_id = ?", (new_id,)
        ).fetchone():
            new_id = generate_sky_id()

        connection.execute(
            "UPDATE users SET sky_id = ? WHERE id = ?",
            (new_id, player["id"])
        )

    connection.commit()
    connection.close()


initialize_database()


def get_logged_in_user():
    user_id = session.get("user_id")

    if not user_id:
        return None

    connection = get_db()

    user = connection.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    connection.close()
    return user


@app.route("/")
def home():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/style.css")
def css_file():
    return send_from_directory(BASE_DIR, "style.css")


@app.route("/script.js")
def js_file():
    return send_from_directory(BASE_DIR, "script.js")

@app.route("/manifest.json")
def manifest_file():
    return send_from_directory(BASE_DIR, "manifest.json")

@app.route("/service-worker.js")
def service_worker_file():
    return send_from_directory(BASE_DIR, "service-worker.js")

@app.route("/icon.png")
def icon_file():
    return send_from_directory(BASE_DIR, "icon.png")

@app.route("/icon-192.png")
def icon_192_file():
    return send_from_directory(BASE_DIR, "icon-192.png")
    
@app.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}

    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    sky_id = generate_sky_id()
    if len(username) < 3 or len(username) > 20:
        return jsonify({
            "success": False,
            "message": "Username must be 3 to 20 characters."
        }), 400

    if not username.replace("_", "").isalnum():
        return jsonify({
            "success": False,
            "message": "Use letters, numbers and underscores only."
        }), 400

    if len(password) < 8:
        return jsonify({
            "success": False,
            "message": "Password must be at least 8 characters."
        }), 400

    player_id = "SKY-" + uuid.uuid4().hex[:8].upper()
    sky_id = generate_sky_id()
    password_hash = generate_password_hash(password)

    connection = get_db()

    try:
        connection.execute("""
            INSERT INTO users
            (player_id, username, password, coins, total_games, total_wins, sky_id)
            VALUES (?, ?, ?, 1000, 0, 0, ?)
        """, (player_id, username, password_hash, sky_id))

        connection.commit()

        user = connection.execute("""
            SELECT id, player_id, sky_id, username, coins,
                   total_games, total_wins
            FROM users WHERE username = ?
        """, (username,)).fetchone()

        session.clear()
        session["user_id"] = user["id"]

        return jsonify({
            "success": True,
            "message": "Account created!",
            "player": dict(user)
        }), 201

    except sqlite3.IntegrityError:
        return jsonify({
            "success": False,
            "message": "Username already exists."
        }), 409

    finally:
        connection.close()


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))

    connection = get_db()

    user = connection.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,)
    ).fetchone()

    connection.close()

    if user is None or not check_password_hash(
        user["password"], password
    ):
        return jsonify({
            "success": False,
            "message": "Incorrect username or password."
        }), 401

    session.clear()
    session["user_id"] = user["id"]

    return jsonify({
        "success": True,
        "player": {
            "player_id": user["player_id"],
            "sky_id": user["sky_id"],
            "username": user["username"],
            "coins": user["coins"],
            "total_games": user["total_games"],
            "total_wins": user["total_wins"]
        }
    })


@app.route("/api/me")
def get_profile():
    user = get_logged_in_user()

    if user is None:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    return jsonify({
        "success": True,
        "player": {
            "player_id": user["player_id"],
            "sky_id": user["sky_id"],
            "username": user["username"],
            "coins": user["coins"],
            "total_games": user["total_games"],
            "total_wins": user["total_wins"]
        }
    })


# START VIRTUAL GAME ROUND
@app.route("/api/game/start", methods=["POST"])
def start_game():
    user = get_logged_in_user()

    if user is None:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    if session.get("round_started"):
        return jsonify({
            "success": False,
            "message": "A round is already running."
        }), 400

    connection = get_db()

    if user["coins"] < 10:
        connection.close()
        return jsonify({
            "success": False,
            "message": "Not enough virtual coins."
        }), 400

    connection.execute("""
        UPDATE users
        SET coins = coins - 10,
            total_games = total_games + 1
        WHERE id = ?
    """, (user["id"],))

    connection.commit()

    updated = connection.execute(
        "SELECT coins FROM users WHERE id = ?",
        (user["id"],)
    ).fetchone()

    connection.close()

    session["round_started"] = time.time()

    return jsonify({
        "success": True,
        "coins": updated["coins"],
        "message": "Round started!"
    })


# CASH OUT AND SAVE VIRTUAL COINS
@app.route("/api/game/cashout", methods=["POST"])
def cashout():
    user = get_logged_in_user()

    if user is None:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    started = session.get("round_started")

    if not started:
        return jsonify({
            "success": False,
            "message": "No active round."
        }), 400

    elapsed = max(0, time.time() - started)

    multiplier = min(1 + (elapsed * 0.1667), 3.0)
    reward = math.floor(10 * multiplier)

    connection = get_db()

    connection.execute("""
        UPDATE users
        SET coins = coins + ?,
            total_wins = total_wins + 1
        WHERE id = ?
    """, (reward, user["id"]))

    connection.commit()

    updated = connection.execute(
        "SELECT coins FROM users WHERE id = ?",
        (user["id"],)
    ).fetchone()

    connection.close()

    session.pop("round_started", None)

    return jsonify({
        "success": True,
        "reward": reward,
        "multiplier": round(multiplier, 2),
        "coins": updated["coins"],
        "message": "Virtual coins saved successfully!"
    })


@app.route("/api/leaderboard")
def leaderboard():
    connection = get_db()

    players = connection.execute("""
        SELECT username, player_id, coins,
               total_games, total_wins
        FROM users
        ORDER BY coins DESC, username ASC
        LIMIT 20
    """).fetchall()

    connection.close()

    return jsonify({
        "success": True,
        "leaderboard": [dict(player) for player in players]
    })


@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()

    return jsonify({
        "success": True,
        "message": "Logged out successfully."
    })


@app.route("/api/health")
def health():
    return jsonify({
        "success": True,
        "message": "SKYRISE backend is running!"
    })


if __name__ == "__main__":
    print("================================")
    print("       SKYRISE GAMING")
    print("================================")
    print("http://127.0.0.1:5000")

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )