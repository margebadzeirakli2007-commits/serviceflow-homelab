import os
import socket

import psycopg
from flask import Flask, jsonify

app = Flask(__name__)


def get_db_connection():
    return psycopg.connect(
        host=os.environ.get("DB_HOST", "db"),
        dbname=os.environ.get("DB_NAME", "labdb"),
        user=os.environ.get("DB_USER", "labuser"),
        password=os.environ["DB_PASSWORD"],
        connect_timeout=3,
    )


@app.route("/")
def index():
    return jsonify(
        message="Hello from homelab!",
        container=socket.gethostname(),
    )


@app.route("/health")
def health():
    return jsonify(status="ok"), 200


@app.route("/db")
def db():
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT version();")
                version = cur.fetchone()[0]
        return jsonify(db="ok", version=version), 200
    except Exception as e:
        return jsonify(db="error", error=str(e)), 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)