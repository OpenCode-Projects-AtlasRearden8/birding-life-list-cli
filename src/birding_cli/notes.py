"""Generate field notes via an OpenAI-compatible endpoint (default Ollama)."""

import json
import urllib.error
import urllib.request
from typing import Any

from .models import Record


DEFAULT_ENDPOINT = "http://localhost:11434/v1"
DEFAULT_MODEL = "llama3"


def _prompt_for_record(record: Record) -> str:
    return (
        f"Write a concise, natural-sounding field note for a birding observation. "
        f"Species: {record.species}. "
        f"Date: {record.date}. "
        f"Location: {record.location}. "
        f"Count: {record.count}. "
        f"Observer notes: {record.notes}."
    )


def generate_field_note(
    record: Record,
    endpoint: str = DEFAULT_ENDPOINT,
    model: str = DEFAULT_MODEL,
) -> str:
    """Call the OpenAI-compatible chat completions endpoint and return the note."""
    url = endpoint.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": _prompt_for_record(record)}],
        "temperature": 0.4,
        "max_tokens": 200,
    }
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.URLError as error:
        raise RuntimeError(f"failed to reach endpoint {url}: {error}") from error
    result: dict[str, Any] = json.loads(raw)
    try:
        return result["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError):
        raise RuntimeError(f"unexpected response from {url}: {raw}")


def write_field_note(
    record: Record,
    endpoint: str = DEFAULT_ENDPOINT,
    model: str = DEFAULT_MODEL,
) -> str:
    """Generate a field note and update the record's notes field in-place."""
    note = generate_field_note(record, endpoint=endpoint, model=model)
    record.notes = note
    return note
