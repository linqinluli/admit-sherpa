"""Configuration management for admit-sherpa."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Project root
PROJECT_ROOT = Path(__file__).parent.parent

# OpenAI settings
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# Database
DB_PATH: Path = PROJECT_ROOT / os.getenv("DB_PATH", "data/programs.db")
SEED_SQL_PATH: Path = PROJECT_ROOT / "data" / "seed_programs.sql"

# Agent settings
MAX_ITERATIONS: int = int(os.getenv("MAX_ITERATIONS", "8"))
MAX_CONSECUTIVE_ERRORS: int = 3
TOKEN_BUDGET: int = 100_000  # total token budget for context window

# Tool defaults
WEB_SEARCH_MAX_RESULTS: int = 8
WEB_FETCH_MAX_TOKENS: int = 4000
STALE_MONTHS_THRESHOLD: int = 6

# Cache TTL for web search results (seconds)
SEARCH_CACHE_TTL: int = 300
# Cache TTL for fetched webpages (seconds)
FETCH_CACHE_TTL: int = 600
