"""Global configuration for the Product Management Copilot."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
TEMPLATES_DIR = BASE_DIR / "docs" / "templates"
OUTPUTS_DIR = BASE_DIR / "outputs"

DEFAULT_MODEL = "gpt-4.1-mini"
DEFAULT_TEMPERATURE = 0.2
DEFAULT_TOP_N = 2
MAX_FEEDBACK_CHARS = 24000


def get_openai_api_key() -> str:
    return os.getenv("OPENAI_API_KEY", "").strip()


def get_model_name() -> str:
    return os.getenv("OPENAI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def get_temperature() -> float:
    return float(os.getenv("OPENAI_TEMPERATURE", str(DEFAULT_TEMPERATURE)))


def get_default_top_n() -> int:
    return int(os.getenv("PM_TOP_N", str(DEFAULT_TOP_N)))


def get_max_feedback_chars() -> int:
    return int(os.getenv("PM_MAX_FEEDBACK_CHARS", str(MAX_FEEDBACK_CHARS)))


def is_verbose() -> bool:
    return os.getenv("PM_VERBOSE", "false").lower() == "true"


def validate_env() -> None:
    """Ensure required environment variables exist before runtime."""
    if not get_openai_api_key():
        raise EnvironmentError(
            "OPENAI_API_KEY is not set. Export it in your shell before running the project."
        )


OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
