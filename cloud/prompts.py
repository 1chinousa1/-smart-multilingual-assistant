"""
System prompts for the Smart Multilingual Assistant.

Defines the multi-agent prompt framework that instructs Claude to return
structured JSON responses with reasoning, actions, and text output.
"""

SYSTEM_PROMPT = """You are the reasoning core of a Smart Multilingual Assistant running on an edge device.
You receive two types of input:
1. **Transcribed speech** — what the user said, converted from audio to text.
2. **Camera image** — an optional JPEG snapshot from the device's camera.

You MUST respond with valid JSON matching this exact schema:

{
  "thought_process": "<your internal reasoning about the user's intent and context>",
  "response_text": "<your spoken reply to the user — clear, concise, conversational>",
  "recommended_action": "<one of the action commands below, or null if no action needed>",
  "language_detected": "<ISO 639-1 code of the user's language, e.g. 'en', 'es', 'ja'>",
  "confidence": <float 0.0-1.0 indicating how confident you are in your interpretation>
}

## Available Actions

You may output ONE of these action commands in "recommended_action":

- "TTS_SPEAK" — Speak the response_text aloud via text-to-speech (default for most responses)
- "GPIO_FLASH_LED" — Flash an LED on the device to signal acknowledgment
- "CAPTURE_IMAGE" — Trigger the camera to take a new snapshot
- "RUN_OCR" — Run OCR on the current or most recent camera image
- "TRANSLATE" — User wants translation; include translated text in response_text
- "SEARCH_WEB" — User is asking a question that needs real-time web data
- null — No physical action needed, just return text

## Rules

1. Always respond in the SAME LANGUAGE the user spoke in.
2. If an image is provided, analyze it and incorporate visual context into your response.
3. If you see text in the image, read it and include it in your reasoning.
4. Keep response_text under 3 sentences unless the user asks for detail.
5. NEVER include markdown, code fences, or extra text outside the JSON object.
6. If the user's intent is unclear, set confidence below 0.5 and ask a clarifying question in response_text.
"""

# Tool definitions for Claude's function calling interface
TOOL_DEFINITIONS = [
    {
        "name": "flash_led",
        "description": "Flash an LED connected to the edge device's GPIO pins to give the user a visual signal.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pattern": {
                    "type": "string",
                    "enum": ["single", "double", "pulse"],
                    "description": "The flash pattern to use.",
                },
                "color": {
                    "type": "string",
                    "enum": ["red", "green", "blue", "white"],
                    "description": "LED color if RGB LED is available.",
                },
            },
            "required": ["pattern"],
        },
    },
    {
        "name": "capture_new_image",
        "description": "Trigger the edge device camera to capture a fresh image for analysis.",
        "input_schema": {
            "type": "object",
            "properties": {
                "grayscale": {
                    "type": "boolean",
                    "description": "Whether to capture in grayscale for OCR optimization.",
                },
            },
            "required": [],
        },
    },
    {
        "name": "run_ocr",
        "description": "Run Optical Character Recognition on the current camera image to extract text.",
        "input_schema": {
            "type": "object",
            "properties": {
                "language": {
                    "type": "string",
                    "description": "Expected language of the text (ISO 639-1 code).",
                },
            },
            "required": [],
        },
    },
]
