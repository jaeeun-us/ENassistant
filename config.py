import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    raise EnvironmentError(
        "OPENAI_API_KEY not found.\n"
        "Create a .env file in the project root with:\n"
        "  OPENAI_API_KEY=sk-proj-..."
    )
