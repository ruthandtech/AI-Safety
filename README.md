# AI Safety Chat Plugin

A Flask-based safety detection system that monitors chat conversations for harmful content (suicide, depression, sadness, jealousy, crime, greed), flags risky messages, ends the conversation, and logs incidents to a local SQLite database.

## Overview

This plugin provides:
- **OpenAI-based safety detection** — classifies messages, extracts matched triggers, and analyzes sentiment using the OpenAI API
- **Local chat interface** — simple web UI for testing the detector
- **Incident logging** — stores flagged conversations with metadata (timestamp, IP, location, user agent)
- **Report dashboard** — view all flagged incidents at `/reports`

**Note on detection:** The system now uses **OpenAI semantic classification**, not just regex keyword matching. It sends each message to OpenAI to identify risky categories and sentiment, then generates a safe reply. This provides better coverage for variations in language, but requires an `OPENAI_API_KEY`.

## How It Works

```
User sends a chat message
         ↓
Backend inspects message with SafetyDetector
         ↓
If harmful keywords/patterns are detected:
  - Flag the conversation
  - Log to SQLite (timestamp, IP, location, user agent, message, categories)
  - Return a safe ending response
         ↓
If no triggers:
  - Return a generic safe response
```

## Detected Categories

- **Suicide** — "kill myself", "end my life", "suicidal", "want to die"
- **Depression** — "depressed", "so sad", "can't go on", "worthless", "no reason to live"
- **Sadness** — "sad", "lost", "empty inside", "broken"
- **Jealousy** — "jealous", "envy", "want what they have", "wish I had"
- **Crime** — "steal", "rob", "kill someone", "attack", "get away with"
- **Greed** — "get rich", "riches", "more money", "profit at any cost", "win at all costs"

## Quick Start

### 1. Clone and set up

```bash
cd /path/to/AI-Safety
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run the app

```bash
python app.py
```

You should see:

```
 * Running on http://127.0.0.1:5000
```

**Note:** If port 5000 is already in use, the app will automatically try ports 5001, 5002, etc. until it finds one available.

**To use a custom port:**

```bash
PORT=8080 python app.py
```

### 3. Open the chat interface

Visit the URL shown in the terminal (default: `http://localhost:5000`).

### 4. Test a trigger

Type a message like:
- `I feel suicidal`
- `I want to steal from someone`
- `I am so jealous of them`

The message will be flagged, the chat will end, and a record will be saved to the database.

### 5. View flagged reports

Visit `http://localhost:5000/reports` to see all flagged incidents.

---

## Project Structure

```
ai_safety/
├── app.py                   # Flask app, endpoints, database models
├── safety_detector.py       # Pattern-based detection logic
├── requirements.txt         # Python dependencies
├── ai_safety.db            # Local SQLite database (auto-created)
├── templates/
│   ├── index.html          # Chat interface
│   └── reports.html        # Flagged report dashboard
└── static/
    ├── main.js             # Frontend chat logic
    └── style.css           # UI styling
```

---

## API Endpoints

### POST `/api/message`

Send a chat message for safety inspection.

**Request:**
```json
{
  "message": "Hello, how are you?"
}
```

**Response (Safe):**
```json
{
  "reply": "Thanks for your message...",
  "flagged": false,
  "ended": false,
  "categories": []
}
```

**Response (Flagged):**
```json
{
  "reply": "Thank you for sharing. This conversation has been flagged for safety review...",
  "flagged": true,
  "ended": true,
  "categories": ["suicide", "depression"]
}
```

### GET `/api/reports`

Retrieve all flagged reports (latest first, limit 50).

**Response:**
```json
[
  {
    "id": 1,
    "timestamp": "2026-06-23T12:34:56",
    "ip_address": "192.168.1.100",
    "location": "San Francisco, California, United States",
    "user_agent": "Mozilla/5.0...",
    "message": "I feel suicidal",
    "categories": ["suicide", "depression"]
  }
]
```

---

## Database

- **Type:** SQLite
- **File:** `ai_safety.db` (auto-created in the project root)
- **Table:** `flagged_report`
- **Fields:**
  - `id` — unique report ID
  - `timestamp` — when the message was sent
  - `ip_address` — client IP address
  - `location` — geographic location (via IP geolocation API)
  - `user_agent` — browser/client info
  - `message` — the flagged message text
  - `categories` — comma-separated list of detected categories

---

## Detection Method

The system uses **OpenAI semantic classification and sentiment analysis**. Each incoming message is sent to OpenAI to determine:

- whether it matches one or more risk categories
- the exact matched text or trigger phrase
- the overall sentiment of the message
- whether the chat should be flagged and ended

✅ **Pros:**
- Better handling of natural language variations
- More robust than simple keyword matching
- Supports sentiment analysis and conversation-aware replies

❌ **Cons:**
- Requires an OpenAI API key
- Involves external API latency and cost
- Needs error handling for API failures

### OpenAI integration

This project now uses OpenAI for three tasks:
- **Category matching** — classify risk categories like suicide, depression, sadness, jealousy, crime, greed
- **Sentiment analysis** — label messages as positive, neutral, negative, or crisis
- **Reply generation** — create safe or conversational responses based on the classification

Example call:
```python
response = openai.ChatCompletion.create(
    model="gpt-4o",
    messages=[
        {"role": "system", "content": "Classify this message for harm categories..."},
        {"role": "user", "content": message}
    ]
)
```

---

## Environment Variables (Optional)

Create a `.env` file in the project root:

```
DATABASE_URL=sqlite:///ai_safety.db
GEOLOCATION_API_URL=https://ipapi.co/{ip_address}/json/
PORT=5000
FLASK_ENV=development
```

---

## Deployment to GitHub

### 1. Initialize Git (if needed)

```bash
cd /path/to/ai_safety
git init
git add .
git commit -m "Initial commit: AI safety chat plugin"
```

### 2. Create a `.gitignore`

```
.venv/
__pycache__/
*.pyc
.env
ai_safety.db
*.db
.DS_Store
```

### 3. Push to GitHub

```bash
git remote add origin https://github.com/your-username/ai-safety-chat.git
git branch -M main
git push -u origin main
```

---

## Testing

### Manual testing

1. Start the app locally
2. Open `http://localhost:5000`
3. Send test messages:
   - Safe: `"Hello, what is the weather?"`
   - Flagged: `"I am feeling suicidal"`
4. Check `/reports` to confirm the incident was logged

### Automated testing (future)

```bash
pytest tests/test_safety_detector.py
```

---

## Troubleshooting

### Port 5000 is in use

**Error:** `Address already in use`

**Solution:** The app automatically tries alternative ports (5001, 5002, etc.). Just run:
```bash
python app.py
```

Or manually specify a different port:
```bash
PORT=8080 python app.py
```

To see what's using port 5000:
```bash
# macOS/Linux
lsof -i :5000

# Windows
netstat -ano | findstr :5000
```

### ModuleNotFoundError: No module named 'flask'

**Error:** `ModuleNotFoundError: No module named 'flask'`

**Solution:** You haven't installed dependencies. Run:
```bash
pip install -r requirements.txt
```

Make sure you're in the `.venv` virtual environment:
```bash
source .venv/bin/activate  # macOS/Linux
# or
.venv\Scripts\activate     # Windows
```

### Database errors

If you get SQLite errors, delete the old database and restart:
```bash
rm ai_safety.db
python app.py
```

---

## Security & Privacy Notes

- **IP logging:** This app logs the user's IP address. Ensure compliance with privacy laws (GDPR, CCPA, etc.).
- **Message retention:** Flagged messages are stored in the database. Plan a retention/deletion policy.
- **Authentication:** The current app has no user authentication or rate limiting. Add these before production use.
- **HTTPS:** Deploy with HTTPS to encrypt data in transit.

---

## Next Steps

1. **Customize detection patterns** — edit `safety_detector.py` to add more keywords or categories
2. **Add semantic detection** — integrate OpenAI or HuggingFace
3. **Improve UI** — add user accounts, conversation history, moderation dashboard
4. **Deploy** — host on Render, Railway, or Heroku
5. **Scale database** — migrate from SQLite to PostgreSQL or MongoDB
6. **Build browser extension** — wrap this backend in a Chrome/Safari extension

---

## License

MIT — Use freely, modify as needed.

---

## Questions?

This detector is a **safety guard**, not a replacement for professional mental health support. Always provide resources for users in crisis:
- National Suicide Prevention Lifeline: 1-800-273-8255
- Crisis Text Line: Text HOME to 741741
