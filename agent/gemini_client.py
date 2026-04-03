"""
Gemini API client wrapper.
Centralises all LLM calls so the rest of the agent stays model-agnostic.
One attempt only — no retries. Failures are surfaced immediately so the
caller can decide whether to create an alert.
"""

import json
import logging
import re

from google import genai
from google.genai import types

from . import config

logger = logging.getLogger("agent.gemini_client")

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        if not config.GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY is not set in .env")
        _client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _client


def ask_gemini(
    prompt: str,
    system_instruction: str | None = None,
    temperature: float = 0.3,
) -> str:
    """
    Send a prompt to Gemini and return the text response.
    Single attempt — raises immediately on failure, no retries.
    """
    client = _get_client()
    gen_config = types.GenerateContentConfig(
        temperature=temperature,
        max_output_tokens=2048,
        system_instruction=system_instruction,
    )
    logger.debug("Sending Gemini request (model=%s, prompt_len=%d)", config.GEMINI_MODEL, len(prompt))
    response = client.models.generate_content(
        model=config.GEMINI_MODEL,
        contents=prompt,
        config=gen_config,
    )
    logger.debug("Gemini response received (%d chars)", len(response.text))
    return response.text.strip()


def _extract_json(raw: str) -> str:
    """
    Extract JSON content from a Gemini response that may contain
    markdown fences (```json ... ``` or ``` ... ```) or leading/trailing prose.
    """
    # Prefer content inside a fenced block (handles ```json\n...\n``` )
    fence_match = re.search(r"```(?:json)?\s*\n(.*?)\n\s*```", raw, re.DOTALL)
    if fence_match:
        return fence_match.group(1).strip()

    # Fall back: strip any outer ``` lines manually
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
    if cleaned.endswith("```"):
        cleaned = cleaned.rsplit("```", 1)[0]
    return cleaned.strip()


def ask_gemini_json(
    prompt: str,
    system_instruction: str | None = None,
    temperature: float = 0.2,
) -> dict | list:
    """
    Ask Gemini and parse the response as JSON.
    Raises on API failure. Returns error dict on parse failure (non-fatal).
    """
    full_prompt = (
        prompt
        + "\n\nIMPORTANT: Respond ONLY with valid JSON. "
        "No markdown fences, no explanation — just the JSON object or array."
    )
    raw = ask_gemini(full_prompt, system_instruction=system_instruction, temperature=temperature)
    cleaned = _extract_json(raw)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        logger.error("Failed to parse Gemini JSON response:\n%s", cleaned[:800])
        return {"error": "Failed to parse Gemini response", "raw": cleaned[:500]}
