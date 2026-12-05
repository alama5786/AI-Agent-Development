"""
config.py  --  one place for every setting.

Production principle: no magic numbers or secrets scattered through the code.
Each value is read from the environment (.env file) and falls back to a safe default,
so behaviour can be changed without editing code.

    MODEL          chat model name                      (default qwen3:4b)
    BASE_URL       OpenAI-compatible server address     (default local Ollama)
    API_KEY        key for that server                  (default "ollama", a dummy)
    MAX_REVISIONS  max times the Coding Agent may run   (default 8)
    MAX_RETRIES    LLM call attempts before giving up   (default 3)
    TIMEOUT        seconds to wait for the LLM          (default 60)
"""
import os

from dotenv import load_dotenv


# Copy the values in the .env file into environment variables.
load_dotenv()


# Which model answers all prompts.
MODEL = os.getenv(
    "MODEL",
    "qwen3:4b"
)


# Where the LLM server lives.
BASE_URL = os.getenv(
    "BASE_URL",
    "http://localhost:11434/v1"
)


# Credential for the server (Ollama ignores it, other providers need a real key).
API_KEY = os.getenv(
    "API_KEY",
    "ollama"
)


# Environment variables are text, so numeric settings are converted with int().
# Revision limit: stops the write -> review -> revise cycle from running forever.
MAX_REVISIONS = int(
    os.getenv(
        "MAX_REVISIONS",
        "8"
    )
)


# How many times llm.call_llm() tries before raising an error.
MAX_RETRIES = int(
    os.getenv(
        "MAX_RETRIES",
        "3"
    )
)


# Seconds the client waits for the model. Local models can be slow, so raise this
# in .env if you see "Request timed out".
TIMEOUT = int(
    os.getenv(
        "TIMEOUT",
        "60"
    )
)
