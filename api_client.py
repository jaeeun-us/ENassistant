from langdetect import detect, LangDetectException
from openai import OpenAI
from config import OPENAI_API_KEY

client = OpenAI(api_key=OPENAI_API_KEY)
MODEL = "gpt-4o-mini"


def detect_language(text: str) -> str:
    """Returns 'ko', 'en', or the detected language code."""
    try:
        return detect(text)
    except LangDetectException:
        return "unknown"


def translate_to_english(korean_text: str) -> str:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a Korean-to-English translator. "
                    "Translate the user's Korean text into natural, idiomatic English — "
                    "the kind a native speaker would actually say or write. "
                    "Avoid literal word-for-word translation; use real expressions and phrasing. "
                    "Output ONLY the English translation — no explanations, "
                    "no labels, no extra commentary."
                ),
            },
            {"role": "user", "content": korean_text},
        ],
        max_tokens=200,
        temperature=0.3,
    )
    return response.choices[0].message.content.strip()


def check_grammar(english_text: str) -> str:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a strict English grammar and usage checker. "
                    "Check for ALL of the following: grammar errors, tense inconsistencies, "
                    "wrong verb forms, unnatural phrasing, word choice issues, and awkward expressions. "
                    "Be thorough — do not overlook subtle errors. "
                    "Only reply 'Looks good!' if the sentence is completely correct AND natural. "
                    "If there are ANY issues, reply in this exact format:\n"
                    "Corrected: <corrected sentence>\n"
                    "Changes: <brief bullet list of what was fixed>\n"
                    "Output nothing else."
                ),
            },
            {"role": "user", "content": english_text},
        ],
        max_tokens=200,
        temperature=0.2,
    )
    return response.choices[0].message.content.strip()
