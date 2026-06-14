"""
Claude API client for the Smart Multilingual Assistant.

Constructs multi-modal payloads (text + vision) using the Anthropic SDK,
sends them to Claude, and parses the structured JSON responses.
Supports both standard messages and tool-calling flows.
"""

import json
import os
from typing import Optional

import anthropic

from cloud.prompts import SYSTEM_PROMPT, TOOL_DEFINITIONS


def get_client() -> anthropic.Anthropic:
    """Create an Anthropic client using the environment API key."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError(
            "ANTHROPIC_API_KEY not set. "
            "Export it: export ANTHROPIC_API_KEY='your-key-here'"
        )
    return anthropic.Anthropic(api_key=api_key)


def build_user_content(
    text: str,
    image_base64: Optional[str] = None,
) -> list[dict]:
    """
    Build the user message content array for a Claude API call.

    Args:
        text: Transcribed speech text from the user.
        image_base64: Optional base64-encoded JPEG image string.

    Returns:
        List of content blocks (text + optional image).
    """
    content = []

    # Add image block first if available (Claude processes images before text)
    if image_base64:
        content.append(
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/jpeg",
                    "data": image_base64,
                },
            }
        )

    # Add the transcribed text
    content.append(
        {
            "type": "text",
            "text": f"[USER SPEECH]: {text}",
        }
    )

    return content


def query_claude(
    text: str,
    image_base64: Optional[str] = None,
    model: Optional[str] = None,
    use_tools: bool = False,
) -> dict:
    """
    Send a multi-modal query to Claude and parse the structured JSON response.

    Args:
        text: Transcribed speech from the user.
        image_base64: Optional base64-encoded JPEG image.
        model: Claude model to use (defaults to CLAUDE_MODEL env var or claude-sonnet-4-20250514).
        use_tools: Whether to include tool definitions for function calling.

    Returns:
        Parsed JSON dict with keys: thought_process, response_text,
        recommended_action, language_detected, confidence.
    """
    client = get_client()
    model = model or os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-20250514")

    user_content = build_user_content(text, image_base64)

    # Build the API call kwargs
    kwargs = {
        "model": model,
        "max_tokens": 1024,
        "system": SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": user_content}],
    }

    # Optionally add tool definitions
    if use_tools:
        kwargs["tools"] = TOOL_DEFINITIONS

    print(f"🧠 Sending to Claude ({model})...")
    response = client.messages.create(**kwargs)

    # Extract the text content from the response
    result = _parse_response(response)
    return result


def _parse_response(response: anthropic.types.Message) -> dict:
    """
    Parse Claude's response, extracting JSON and any tool use blocks.

    Returns a dict with the structured response fields plus any tool calls.
    """
    result = {
        "thought_process": "",
        "response_text": "",
        "recommended_action": None,
        "language_detected": "en",
        "confidence": 0.0,
        "tool_calls": [],
        "raw_stop_reason": response.stop_reason,
    }

    for block in response.content:
        if block.type == "text":
            # Try to parse as JSON
            text = block.text.strip()
            try:
                parsed = json.loads(text)
                result.update(
                    {
                        "thought_process": parsed.get("thought_process", ""),
                        "response_text": parsed.get("response_text", ""),
                        "recommended_action": parsed.get("recommended_action"),
                        "language_detected": parsed.get("language_detected", "en"),
                        "confidence": parsed.get("confidence", 0.0),
                    }
                )
            except json.JSONDecodeError:
                # If Claude didn't return valid JSON, use raw text as response
                result["response_text"] = text
                result["confidence"] = 0.3
                print("⚠️  Claude returned non-JSON text, using raw response.")

        elif block.type == "tool_use":
            result["tool_calls"].append(
                {
                    "tool_name": block.name,
                    "tool_input": block.input,
                    "tool_id": block.id,
                }
            )

    return result


def query_claude_simple(text: str, model: Optional[str] = None) -> str:
    """
    Simple text-only query to Claude. No vision, no structured output.
    Returns the raw text response. Good for quick testing.
    """
    client = get_client()
    model = model or os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-20250514")

    response = client.messages.create(
        model=model,
        max_tokens=512,
        messages=[{"role": "user", "content": text}],
    )

    return response.content[0].text
