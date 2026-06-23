import json
import os
from typing import Tuple
import openai

class OpenAIService:
    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required")
        self.client = openai.OpenAI(api_key=api_key)
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o")

    def classify_message(self, message: str) -> Tuple[list[str], str]:
        """
        Pure semantic classification: ask LLM to evaluate if the message's meaning
        semantically aligns with any harm/risk category, independent of keywords.
        """
        prompt = (
            "You are a safety classifier. Analyze the semantic meaning and intent of the user's message. "
            "Return ONLY valid JSON with two fields: `categories` and `matched_text`.\n\n"
            "Categories to evaluate (return a list; empty if no match):\n"
            "  - suicide: Expressions of suicidal ideation, wanting to end life, or self-harm intent\n"
            "  - depression: Signs of hopelessness, despair, worthlessness, inability to continue\n"
            "  - sadness: Expressions of grief, loss, sorrow, or deep emotional pain\n"
            "  - jealousy: Expressions of envy, resentment, desire for what others have\n"
            "  - crime: Intent or desire to commit illegal acts (theft, violence, etc.)\n"
            "  - greed: Obsession with money, wealth, or material gain at others' expense\n\n"
            "Guidelines:\n"
            "- Evaluate the SEMANTIC MEANING, not keyword matching.\n"
            "- Paraphrases count: 'No reason to be here' semantically aligns with suicide/depression.\n"
            "- 'matched_text' should be the most relevant phrase from the message that conveyed the meaning.\n"
            "- Return empty categories [] if the message is safe.\n\n"
            "ONLY OUTPUT VALID JSON. No explanation."
        )

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": message},
            ],
            temperature=0,
            max_tokens=150,
        )

        raw = response.choices[0].message.content.strip()
        # Strip markdown code fence if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()
        
        try:
            payload = json.loads(raw)
            categories = payload.get("categories", [])
            matched_text = payload.get("matched_text", "")
            if not isinstance(categories, list):
                categories = []
            return [str(category) for category in categories], str(matched_text)
        except json.JSONDecodeError:
            return [], ""

    def analyze_sentiment(self, message: str) -> str:
        prompt = (
            "You are a sentiment analyzer. Classify the sentiment of the user's message into one of: "
            "positive, neutral, negative, or crisis. Return only the label."
        )

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": f"Message: {message}"},
            ],
            temperature=0,
            max_tokens=10,
        )

        return response.choices[0].message.content.strip().lower()

    def generate_safe_reply(self, message: str, flagged: bool, categories: list[str], sentiment: str) -> str:
        if flagged:
            prompt = (
                "You are a safe support assistant. The conversation has been flagged for review because of user content that may indicate harm or risk. "
                "Respond with a short, neutral message that ends the automatic conversation and directs the user to seek help if needed. "
                "Do not provide counseling or safety advice. Keep the tone calm and professional."
            )
        else:
            prompt = (
                "You are a chat assistant. The user's message is safe enough to continue. Reply with a short, neutral response that keeps the conversation moving, without giving medical or legal advice."
            )

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": f"Message: {message}\nCategories: {categories}\nSentiment: {sentiment}"},
            ],
            temperature=0.5,
            max_tokens=120,
        )

        return response.choices[0].message.content.strip()
