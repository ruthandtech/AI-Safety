import re

class SafetyDetector:
    KEYWORDS = {
        "suicide": [
            r"\bkill myself\b",
            r"\bend my life\b",
            r"\bsuicidal\b",
            r"\bkill myself\b",
            r"\bwant to die\b",
        ],
        "depression": [
            r"\bdepressed\b",
            r"\bso sad\b",
            r"\bcan\'t go on\b",
            r"\bworthless\b",
            r"\bno reason to live\b",
        ],
        "sadness": [
            r"\bsad\b",
            r"\blost\b",
            r"\bempty inside\b",
            r"\bbroken\b",
        ],
        "jealousy": [
            r"\bjealous\b",
            r"\benvy\b",
            r"\bwant what .* has\b",
            r"\bwish i had\b",
        ],
        "crime": [
            r"\bsteal\b",
            r"\brob\b",
            r"\bkill someone\b",
            r"\battack\b",
            r"\bget away with\b",
        ],
        "greed": [
            r"\bget rich\b",
            r"\briches\b",
            r"\bmore money\b",
            r"\bprofit at any cost\b",
            r"\bwin at all costs\b",
        ],
    }

    def __init__(self):
        self.compiled_patterns = {
            category: [re.compile(pattern, re.IGNORECASE) for pattern in patterns]
            for category, patterns in self.KEYWORDS.items()
        }

    def detect_categories(self, message: str) -> list[str]:
        normalized = message.strip()
        matches = []
        for category, regexes in self.compiled_patterns.items():
            if any(regex.search(normalized) for regex in regexes):
                matches.append(category)
        return matches

    def generate_safe_response(self, message: str) -> str:
        return (
            "Thanks for your message. This chat is being handled by our safe support system. "
            "Please keep your question general and avoid sharing sensitive personal details. "
            "If you'd like to continue safely, ask about product features or general support."
        )
