"""llm.py — the one place a chat model is called from, and where the API key is read.

Anything that needs a chat model is handed a "chat client": an object with one
method,

    chat(model, system, user, json_mode=False, temperature=0.0)
        → (text, tokens_in, tokens_out)

OpenAIChat below is the real one. A test passes a scripted one with the same
method, and another provider can be added as one more class.

The models a person may choose between on screen are listed in models.yaml
(the last part of this file reads it).

Trying again after a rate limit is left to the CallRecorder (src/pipeline/calls.py),
which counts the retries. The OpenAI library's own retries are switched off, so
no retry goes uncounted.
"""
from __future__ import annotations

import functools
import os
from pathlib import Path

import yaml
from pydantic import BaseModel

from src.pipeline.calls import TransientError
from src.pipeline.cost import PRICES, add_price

KEY_NAME = "OPENAI_API_KEY"
MODELS_FILE = Path(__file__).resolve().parents[2] / "models.yaml"


# ─── The API key ────────────────────────────────────────────────────────────

def load_env() -> None:
    """Read the .env file of this project, or of a folder above it.

    A value that is already set in the environment is left alone.
    """
    try:
        from dotenv import load_dotenv
    except ImportError:
        return

    this_file = Path(__file__).resolve()
    folders_to_try = this_file.parents[2:6]    # the eka folder, then up to three above it

    for folder in folders_to_try:
        env_file = folder / ".env"
        if env_file.exists():
            load_dotenv(env_file, override=False)
            return


def live_available() -> bool:
    """Is there an API key, so that a real model can be called?"""
    return has_key(KEY_NAME)


def has_key(key_name: str) -> bool:
    """Is this entry in the .env file (or already in the environment)?"""
    load_env()
    return bool(os.environ.get(key_name))


@functools.cache        # made once for each set of arguments, then used again
def openai_client(timeout: float = 60.0, key_name: str = KEY_NAME, base_url: str | None = None):
    """The OpenAI library's client, with the API key taken from .env.

    The client is made once and used again, so that each call does not open a
    new connection (which would add to every question's latency).

    Its own retries are switched off: trying again is left to the CallRecorder,
    which counts the retries.
    """
    load_env()
    api_key = os.environ.get(key_name)
    if not api_key:
        raise RuntimeError(f"{key_name} is not set. "
                           "Add it to the .env file to use a live model.")

    from openai import OpenAI
    return OpenAI(api_key=api_key, base_url=base_url, max_retries=0, timeout=timeout)


def failures_worth_retrying() -> tuple:
    """The OpenAI errors that pass by themselves: a rate limit, a timeout, a network blip."""
    import openai
    return (
        openai.RateLimitError,
        openai.APITimeoutError,
        openai.APIConnectionError,
        openai.InternalServerError,
    )


# ─── The OpenAI chat client ─────────────────────────────────────────────────

class OpenAIChat:
    def __init__(self, timeout: float = 60.0, key_name: str = KEY_NAME,
                 base_url: str | None = None) -> None:
        """`key_name` and `base_url` are only given for a provider other than OpenAI
        that accepts requests in OpenAI's format (see models.yaml)."""
        self.client = openai_client(timeout, key_name, base_url)

    def chat(self, model: str, system: str, user: str, *, json_mode: bool = False,
             temperature: float = 0.0) -> tuple[str, int, int]:
        """Send one system message and one user message. Returns (text, tokens_in, tokens_out)."""
        extra = {}
        if json_mode:
            extra["response_format"] = {"type": "json_object"}

        try:
            response = self.client.chat.completions.create(
                model=model,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                **extra,
            )
        except failures_worth_retrying() as error:
            raise TransientError(f"{type(error).__name__}: {error}") from error

        text = response.choices[0].message.content or ""
        usage = response.usage
        return text, usage.prompt_tokens, usage.completion_tokens


# ─── The models listed in models.yaml ───────────────────────────────────────

class ChatModel(BaseModel):
    """One entry of models.yaml."""
    name: str
    key: str = KEY_NAME             # the name of the .env entry that holds its API key
    price_in: float | None = None   # US dollars per one million tokens sent
    price_out: float | None = None  # US dollars per one million tokens received
    base_url: str | None = None     # only for a provider other than OpenAI

    def has_key(self) -> bool:
        """Is this model's API key in .env? Without it the model cannot be called."""
        return has_key(self.key)


def load_models(path: str | Path = MODELS_FILE) -> list[ChatModel]:
    """Read models.yaml. Every model in it must end up with a price."""
    file_text = Path(path).read_text(encoding="utf-8")
    entries = yaml.safe_load(file_text)["models"]

    models = []
    for entry in entries:
        model = ChatModel(**entry)

        brings_its_own_price = model.price_in is not None and model.price_out is not None
        if brings_its_own_price:
            add_price(model.name, model.price_in, model.price_out)
        elif model.name not in PRICES:
            raise ValueError(f"{Path(path).name}: '{model.name}' needs price_in and price_out.")

        models.append(model)

    return models


def find_model(name: str) -> ChatModel | None:
    for model in load_models():
        if model.name == name:
            return model
    return None


def check_model_is_listed(name: str) -> str:
    """Used by a settings class: a model that models.yaml does not list is refused."""
    if find_model(name) is None:
        listed = ", ".join(model.name for model in load_models())
        raise ValueError(f"'{name}' is not listed in models.yaml (listed: {listed})")
    return name


def chat_client_for(model_name: str) -> OpenAIChat:
    """The chat client for a model listed in models.yaml, with that model's key and address."""
    model = find_model(model_name)
    if model is None:
        raise ValueError(f"'{model_name}' is not listed in models.yaml")
    return OpenAIChat(key_name=model.key, base_url=model.base_url)
