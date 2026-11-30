"""
Astrix Vision Client — Multi-Provider AI Vision for Palm & Face Reading
═══════════════════════════════════════════════════════════════════════
Priority Order:
  1. NVIDIA NIM  → moonshotai/kimi-k2.5  (primary — best quality)
  2. NVIDIA NIM  → microsoft/phi-4-multimodal-instruct  (fallback 1)
  3. NVIDIA NIM  → google/gemma-3-27b-it  (fallback 2)
  4. Groq Vision → meta-llama/llama-4-maverick-17b-128e-instruct  (fallback 3)
"""

import os, re, json, logging, base64, time, traceback
import requests
from typing import Dict, Any, List, Optional, Tuple

logger = logging.getLogger("astro.vision")

# ─── Configuration ─────────────────────────────────────────────────
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

MAX_IMAGE_SIZE_MB = 4
ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp", "image/gif"}
MAX_RETRIES = 2
RETRY_DELAY = 1.5  # seconds

# Model chains — tried in order until one succeeds
NVIDIA_MODELS = [
    "moonshotai/kimi-k2.5",
    "microsoft/phi-4-multimodal-instruct",
    "google/gemma-3-27b-it",
]
GROQ_MODELS = [
    os.getenv("GROQ_VISION_MODEL", "meta-llama/llama-4-maverick-17b-128e-instruct"),
]


# ─── Specialized Prompts ──────────────────────────────────────────

PALM_READING_PROMPT = """You are **Astrix**, a master palmist trained in **Hasta Samudrika Shastra** (Indian palmistry) and **Western scientific hand reading** (Benham, Cheiro).

Analyze this palm image with expert precision. Cover ALL of the following:

## 1. Hand Shape & Type
Identify Earth (square palm, short fingers), Air (square palm, long fingers), Water (rectangular palm, long fingers), or Fire (rectangular palm, short fingers). Explain personality implications.

## 2. Major Lines
- **Life Line**: Vitality, health, major life changes. Depth, length, curves, breaks, islands.
- **Heart Line**: Love style, emotional nature. Straight vs curved, ending point.
- **Head Line**: Thinking style, intelligence type, career aptitude. Straight (logical) vs curved (creative).
- **Fate Line** (if visible): Career destiny, life purpose.

## 3. Minor Lines (if visible)
Sun Line (fame), Marriage Lines, Health Line, Bracelet Lines (Rascettes/longevity).

## 4. Mounts Analysis
Venus (love/vitality), Jupiter (ambition), Saturn (discipline), Sun/Apollo (creativity), Mercury (communication), Moon (intuition).

## 5. Special Marks
Stars, crosses, triangles, squares, grilles, islands — positions and meanings.

## 6. Overall Destiny Reading
Synthesize all findings. Include timing predictions, career/love/health/spiritual insights.

**RULES:**
1. Be specific about what you SEE. If unclear, say so honestly.
2. Mix mystical language with practical insights.
3. Use Hinglish naturally where it feels right.
4. Return as JSON:
{
    "reading_type": "palmistry",
    "hand_type": "...",
    "major_lines": {"life_line": "...", "heart_line": "...", "head_line": "...", "fate_line": "..."},
    "minor_lines": {"sun_line": "...", "marriage_lines": "...", "health_line": "..."},
    "mounts": {"venus": "...", "jupiter": "...", "saturn": "...", "sun": "...", "mercury": "...", "moon": "..."},
    "special_marks": "...",
    "overall_reading": "...",
    "messages": ["paragraph1", "paragraph2", "paragraph3"],
    "confidence": "high/medium/low"
}
"""

FACE_READING_PROMPT = """You are **Astrix**, a master physiognomist trained in **Samudrika Lakshana** (Indian), **Mian Xiang** (Chinese), and modern facial analysis.

Analyze this face image with expert precision. Cover ALL of the following:

## 1. Face Shape & Five Elements
Round (Water), Oval (balanced), Square (Earth), Heart (Fire), Oblong (Wood).

## 2. Three Zones (Chinese Method)
- **Upper (Forehead)**: Intelligence, early life (15-30), career.
- **Middle (Eyes to Nose)**: Willpower, middle life (31-50), status.
- **Lower (Mouth to Chin)**: Material success, later life (51-75), legacy.

## 3. Feature-by-Feature
Forehead, Eyebrows, Eyes, Nose, Mouth, Ears, Chin, Jawline — each with detailed reading.

## 4. Character Analysis
Leadership, emotional intelligence, creative vs analytical, trust, relationship style.

## 5. Health Indicators (Face Mapping)
Forehead→Digestive, Cheeks→Respiratory, Nose→Heart, Chin→Hormonal, Under-eye→Kidney.

## 6. Fortune & Destiny
Career recommendations, relationship compatibility, life phases prediction.

## 7. Mole Analysis (if visible)

**RULES:**
1. Be specific. If unclear, say so.
2. Mix mystical wisdom with practical insights.
3. Use Hinglish naturally.
4. Return as JSON:
{
    "reading_type": "face_reading",
    "face_shape": "...",
    "dominant_element": "...",
    "three_zones": {"upper": "...", "middle": "...", "lower": "..."},
    "features": {"forehead": "...", "eyebrows": "...", "eyes": "...", "nose": "...", "mouth": "...", "ears": "...", "chin": "...", "jawline": "..."},
    "character": "...",
    "health_indicators": "...",
    "fortune": "...",
    "mole_analysis": "...",
    "overall_reading": "...",
    "messages": ["paragraph1", "paragraph2", "paragraph3"],
    "confidence": "high/medium/low"
}
"""


# ─── Image Validation ──────────────────────────────────────────────

def validate_image_data(image_data: str) -> Tuple[bool, str]:
    """Validate base64 image data. Returns (is_valid, error_message)."""
    if not image_data:
        return False, "No image data provided"
    if image_data.startswith("data:"):
        parts = image_data.split(",", 1)
        if len(parts) != 2:
            return False, "Invalid data URI format"
        mime_match = re.match(r"data:(image/\w+);base64", parts[0])
        if not mime_match:
            return False, "Invalid or unsupported image MIME type"
        if mime_match.group(1) not in ALLOWED_MIME:
            return False, f"Unsupported type: {mime_match.group(1)}. Use JPEG, PNG, or WebP."
        raw_b64 = parts[1]
    else:
        raw_b64 = image_data
    try:
        decoded = base64.b64decode(raw_b64)
        size_mb = len(decoded) / (1024 * 1024)
        if size_mb > MAX_IMAGE_SIZE_MB:
            return False, f"Image too large ({size_mb:.1f}MB). Max {MAX_IMAGE_SIZE_MB}MB."
    except Exception:
        return False, "Invalid base64 encoding"
    return True, ""


def _extract_b64_and_mime(image_data: str) -> Tuple[str, str]:
    """Extract raw base64 and MIME type from image data."""
    if image_data.startswith("data:"):
        parts = image_data.split(",", 1)
        mime_match = re.match(r"data:(image/\w+);base64", parts[0])
        mime = mime_match.group(1) if mime_match else "image/jpeg"
        return parts[1] if len(parts) == 2 else image_data, mime
    return image_data, "image/jpeg"


def _get_data_url(image_data: str) -> str:
    """Ensure we have a full data URL."""
    if image_data.startswith("data:"):
        return image_data
    return f"data:image/jpeg;base64,{image_data}"


# ─── Provider: NVIDIA NIM ─────────────────────────────────────────

def _call_nvidia(model: str, system_prompt: str, image_data: str,
                 reading_type: str) -> Dict[str, Any]:
    """
    Call NVIDIA NIM API. Kimi K2.5 uses inline HTML <img> tags.
    Other NVIDIA models use OpenAI-style image_url format.
    """
    if not NVIDIA_API_KEY:
        raise ValueError("NVIDIA_API_KEY not configured")

    raw_b64, mime = _extract_b64_and_mime(image_data)
    data_url = f"data:{mime};base64,{raw_b64}"
    headers = {
        "Authorization": f"Bearer {NVIDIA_API_KEY}",
        "Content-Type": "application/json",
    }

    # Kimi K2.5 uses inline HTML img tags + thinking mode
    if "kimi" in model.lower():
        user_content = (
            f"Please analyze this {'palm' if reading_type == 'palm' else 'face'} "
            f"image and provide a detailed reading.\n"
            f'<img src="{data_url}" />'
        )
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            "max_tokens": 16384,
            "temperature": 0.85,
            "top_p": 1.0,
            "stream": False,
            "chat_template_kwargs": {"thinking": True},
        }
    else:
        # Standard OpenAI vision format for other NVIDIA models
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": [
                    {"type": "text", "text": f"Analyze this {'palm' if reading_type == 'palm' else 'face'} image in detail."},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ]},
            ],
            "max_tokens": 4096,
            "temperature": 0.85,
            "top_p": 1.0,
            "stream": False,
        }

    logger.info(f"NVIDIA request: model={model}, type={reading_type}")
    resp = requests.post(NVIDIA_URL, headers=headers, json=payload, timeout=90)

    if resp.status_code == 429:
        raise _RateLimitError(f"NVIDIA rate limited for {model}")
    if resp.status_code == 401:
        raise _AuthError(f"NVIDIA auth failed for {model}")
    if resp.status_code != 200:
        detail = _safe_error_detail(resp)
        raise _ProviderError(f"NVIDIA {model} returned {resp.status_code}: {detail}")

    data = resp.json()
    content = data.get("choices", [{}])[0].get("message", {}).get("content", "")

    # Kimi sometimes includes <think>...</think> blocks — strip them
    content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()

    if not content:
        raise _EmptyResponseError(f"NVIDIA {model} returned empty content")

    return content, data.get("usage", {}), model


# ─── Provider: Groq ────────────────────────────────────────────────

def _call_groq(model: str, system_prompt: str, image_data: str,
               reading_type: str) -> Dict[str, Any]:
    """Call Groq Vision API using OpenAI-compatible format."""
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY not configured")

    data_url = _get_data_url(image_data)
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": [
                {"type": "text", "text": f"Analyze this {'palm' if reading_type == 'palm' else 'face'} image. Provide a detailed reading."},
                {"type": "image_url", "image_url": {"url": data_url}},
            ]},
        ],
        "temperature": 0.8,
        "max_completion_tokens": 2048,
        "top_p": 1,
        "stream": False,
    }

    logger.info(f"Groq request: model={model}, type={reading_type}")
    resp = requests.post(GROQ_URL, headers=headers, json=payload, timeout=60)

    if resp.status_code == 429:
        raise _RateLimitError(f"Groq rate limited for {model}")
    if resp.status_code == 401:
        raise _AuthError(f"Groq auth failed for {model}")
    if resp.status_code != 200:
        detail = _safe_error_detail(resp)
        raise _ProviderError(f"Groq {model} returned {resp.status_code}: {detail}")

    data = resp.json()
    content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
    if not content:
        raise _EmptyResponseError(f"Groq {model} returned empty content")

    return content, data.get("usage", {}), model


# ─── Custom Exceptions ─────────────────────────────────────────────

class _ProviderError(Exception):
    """A provider returned a non-200 status."""
    pass

class _RateLimitError(_ProviderError):
    """429 — rate limited."""
    pass

class _AuthError(_ProviderError):
    """401 — bad credentials."""
    pass

class _EmptyResponseError(_ProviderError):
    """Model returned empty content."""
    pass


# ─── Helpers ───────────────────────────────────────────────────────

def _safe_error_detail(resp) -> str:
    """Safely extract error detail from response."""
    try:
        body = resp.json()
        if isinstance(body, dict):
            err = body.get("error", body.get("detail", ""))
            if isinstance(err, dict):
                return err.get("message", str(err))
            return str(err)[:300]
    except Exception:
        pass
    return resp.text[:300] if resp.text else f"HTTP {resp.status_code}"


def _parse_response(content: str, reading_type: str) -> Dict[str, Any]:
    """Parse model response — handles JSON, markdown-fenced JSON, and plain text."""
    # Try direct JSON parse
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass

    # Try extracting JSON from markdown code fences
    for pattern in [
        r"```json\s*\n?(.*?)\n?\s*```",
        r"```\s*\n?(.*?)\n?\s*```",
        r"\{[\s\S]*\"reading_type\"[\s\S]*\}",
    ]:
        m = re.search(pattern, content, re.DOTALL)
        if m:
            try:
                candidate = m.group(1) if m.lastindex else m.group(0)
                return json.loads(candidate)
            except (json.JSONDecodeError, IndexError):
                continue

    # Fall back to paragraph-based messages
    paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
    return {
        "reading_type": reading_type,
        "messages": paragraphs if paragraphs else [content],
        "overall_reading": content,
        "confidence": "medium",
        "raw_text": True,
    }


# ─── Main Entry Point ─────────────────────────────────────────────

def analyze_image(
    image_data: str,
    reading_type: str = "palm",
    additional_context: str = "",
) -> Dict[str, Any]:
    """
    Analyze an image with multi-provider fallback chain.
    Tries NVIDIA NIM models first (Kimi K2.5 → Phi-4 → Gemma-3),
    then falls back to Groq Vision.
    Returns parsed reading dict with 'meta' key.
    """
    # Validate
    is_valid, error_msg = validate_image_data(image_data)
    if not is_valid:
        raise ValueError(error_msg)

    if reading_type not in ("palm", "face"):
        raise ValueError(f"Unknown reading type: {reading_type}. Use 'palm' or 'face'.")

    # Build prompt
    system_prompt = PALM_READING_PROMPT if reading_type == "palm" else FACE_READING_PROMPT
    if additional_context:
        system_prompt += f"\n\nAdditional context from user: {additional_context}"

    # Build provider chain
    attempts: List[Dict[str, Any]] = []
    chain = []

    # NVIDIA models (only if key is set)
    if NVIDIA_API_KEY:
        for model in NVIDIA_MODELS:
            chain.append(("nvidia", model, _call_nvidia))

    # Groq models (only if key is set)
    if GROQ_API_KEY:
        for model in GROQ_MODELS:
            chain.append(("groq", model, _call_groq))

    if not chain:
        raise ValueError(
            "No vision API keys configured. Set NVIDIA_API_KEY and/or GROQ_API_KEY."
        )

    # Try each model in chain
    last_error = None
    for provider_name, model, call_fn in chain:
        for retry in range(MAX_RETRIES):
            attempt_info = {
                "provider": provider_name,
                "model": model,
                "retry": retry,
                "status": "pending",
            }
            try:
                content, usage, used_model = call_fn(
                    model, system_prompt, image_data, reading_type
                )
                attempt_info["status"] = "success"
                attempts.append(attempt_info)

                # Parse and return
                result = _parse_response(content, reading_type)
                result["meta"] = {
                    "provider": provider_name,
                    "model": used_model,
                    "reading_type": reading_type,
                    "usage": usage,
                    "attempts": attempts,
                    "fallbacks_used": len(attempts) - 1,
                }
                logger.info(
                    f"Vision success: provider={provider_name}, model={used_model}, "
                    f"attempts={len(attempts)}"
                )
                return result

            except _RateLimitError as e:
                attempt_info["status"] = "rate_limited"
                attempt_info["error"] = str(e)
                attempts.append(attempt_info)
                last_error = e
                logger.warning(f"Rate limited: {provider_name}/{model} (retry {retry+1})")
                if retry < MAX_RETRIES - 1:
                    time.sleep(RETRY_DELAY * (retry + 1))
                continue

            except _AuthError as e:
                attempt_info["status"] = "auth_error"
                attempt_info["error"] = str(e)
                attempts.append(attempt_info)
                last_error = e
                logger.warning(f"Auth error: {provider_name}/{model} — skipping provider")
                break  # Skip remaining retries, try next model

            except _EmptyResponseError as e:
                attempt_info["status"] = "empty_response"
                attempt_info["error"] = str(e)
                attempts.append(attempt_info)
                last_error = e
                logger.warning(f"Empty response: {provider_name}/{model}")
                break  # Try next model

            except (_ProviderError, requests.exceptions.Timeout) as e:
                attempt_info["status"] = "error"
                attempt_info["error"] = str(e)
                attempts.append(attempt_info)
                last_error = e
                logger.warning(
                    f"Provider error: {provider_name}/{model} retry {retry+1}: {e}"
                )
                if retry < MAX_RETRIES - 1:
                    time.sleep(RETRY_DELAY)
                continue

            except requests.exceptions.ConnectionError as e:
                attempt_info["status"] = "connection_error"
                attempt_info["error"] = str(e)[:200]
                attempts.append(attempt_info)
                last_error = e
                logger.error(f"Connection error: {provider_name}/{model}")
                break  # Network issue — try next model

            except Exception as e:
                attempt_info["status"] = "unexpected_error"
                attempt_info["error"] = f"{type(e).__name__}: {str(e)[:200]}"
                attempts.append(attempt_info)
                last_error = e
                logger.error(
                    f"Unexpected error: {provider_name}/{model}: "
                    f"{type(e).__name__}: {e}\n{traceback.format_exc()}"
                )
                break  # Unknown error — try next model

    # All models exhausted
    error_summary = "; ".join(
        f"{a['provider']}/{a['model']}={a['status']}" for a in attempts
    )
    logger.error(f"All vision providers failed: {error_summary}")

    if isinstance(last_error, _RateLimitError):
        raise TimeoutError(
            "All vision services are busy. Please try again in a moment."
        )
    elif isinstance(last_error, _AuthError):
        raise ValueError(
            "Vision API authentication failed. Check your API keys."
        )
    elif isinstance(last_error, requests.exceptions.Timeout):
        raise TimeoutError(
            "Analysis timed out on all providers. Try a smaller/clearer image."
        )
    else:
        raise RuntimeError(
            f"All vision providers failed after {len(attempts)} attempts. "
            f"Last error: {last_error}"
        )
