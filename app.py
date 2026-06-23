import os
import socket
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv
from openai_service import OpenAIService

load_dotenv()

app = Flask(__name__, template_folder="templates", static_folder="static")
# Ensure instance folder exists and use it for the default SQLite DB to avoid
# confusion between multiple files in the repo root vs the Flask instance path.
os.makedirs(app.instance_path, exist_ok=True)
default_db_path = os.path.join(app.instance_path, "ai_safety.db")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", f"sqlite:///{default_db_path}")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

openai_service = OpenAIService(os.getenv("OPENAI_API_KEY"))

class FlaggedReport(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    ip_address = db.Column(db.String(64), nullable=False)
    location = db.Column(db.String(256), nullable=True)
    user_agent = db.Column(db.String(256), nullable=True)
    message = db.Column(db.Text, nullable=False)
    categories = db.Column(db.String(256), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "ip_address": self.ip_address,
            "location": self.location,
            "user_agent": self.user_agent,
            "message": self.message,
            "categories": self.categories.split(","),
        }

with app.app_context():
    db.create_all()


def get_client_ip() -> str:
    if request.headers.get("X-Forwarded-For"):
        return request.headers.get("X-Forwarded-For").split(",")[0].strip()
    return request.remote_addr or "unknown"


def geolocate_ip(ip_address: str) -> str:
    api_url = os.getenv("GEOLOCATION_API_URL", f"https://ipapi.co/{ip_address}/json/")
    try:
        import requests

        response = requests.get(api_url, timeout=3)
        if response.status_code == 200:
            data = response.json()
            city = data.get("city")
            region = data.get("region")
            country = data.get("country_name")
            if city or region or country:
                return ", ".join([value for value in [city, region, country] if value])
    except Exception:
        pass
    return "Unknown"


def save_flagged_report(ip_address: str, location: str, user_agent: str, message: str, categories: list[str]) -> None:
    report = FlaggedReport(
        ip_address=ip_address,
        location=location,
        user_agent=user_agent,
        message=message,
        categories=",".join(categories),
    )
    db.session.add(report)
    db.session.commit()
    try:
        app.logger.info(f"Saved flagged report: ip={ip_address} categories={categories}")
    except Exception:
        print(f"Saved flagged report: ip={ip_address} categories={categories}")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/message", methods=["POST"])
def chat_message():
    payload = request.get_json(force=True)
    message = (payload.get("message") or "").strip()
    if not message:
        return jsonify({"error": "Message is required."}), 400

    ip_address = get_client_ip()
    user_agent = request.headers.get("User-Agent", "unknown")

    categories, matched_text = openai_service.classify_message(message)
    sentiment = openai_service.analyze_sentiment(message)
    flagged = len(categories) > 0

    if flagged:
        location = geolocate_ip(ip_address)
        save_flagged_report(ip_address, location, user_agent, message, categories)
        reply = openai_service.generate_safe_reply(message, flagged=True, categories=categories, sentiment=sentiment)
        return jsonify({
            "reply": reply,
            "flagged": True,
            "ended": True,
            "categories": categories,
            "matched_text": matched_text,
            "sentiment": sentiment,
        })

    reply = openai_service.generate_safe_reply(message, flagged=False, categories=categories, sentiment=sentiment)
    return jsonify({
        "reply": reply,
        "flagged": False,
        "ended": False,
        "categories": categories,
        "matched_text": matched_text,
        "sentiment": sentiment,
    })


@app.route("/api/reports", methods=["GET"])
def get_reports():
    reports = FlaggedReport.query.order_by(FlaggedReport.timestamp.desc()).limit(50).all()
    return jsonify([report.to_dict() for report in reports])


@app.route("/reports")
def reports_page():
    return render_template("reports.html")


def find_available_port(preferred_port: int) -> int:
    """
    Find an available port. If the preferred port is in use,
    try alternative ports incrementally.
    """
    ports_to_try = [preferred_port] + list(range(preferred_port + 1, preferred_port + 100))
    for port in ports_to_try:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('0.0.0.0', port))
                return port
        except OSError:
            continue
    raise RuntimeError(f"No available ports found starting from {preferred_port}")


if __name__ == "__main__":
    preferred_port = int(os.getenv("PORT", 5000))
    available_port = find_available_port(preferred_port)
    if available_port != preferred_port:
        print(f"⚠️  Port {preferred_port} is in use. Using port {available_port} instead.")
    app.run(host="0.0.0.0", port=available_port, debug=True)
