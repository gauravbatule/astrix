"""
Groq Vision API Client for Astrix Astrology Engine.
Handles image analysis for palmistry, face reading, and aura interpretation.
"""

import os
import logging
import base64

logger = logging.getLogger("astro.groq")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_VISION_MODEL", "llama-3.2-90b-vision-preview")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

# Service-specific prompts for image analysis
IMAGE_PROMPTS = {
    "palmistry": (
        "You are Astrix, a master palmist. Analyze this palm image in detail. "
        "Identify the major lines (Heart, Head, Life, Fate) and their characteristics. "
        "Note any special markings, mounts, and finger proportions. "
        "Provide astrological insights based on what you observe. "
        "Be specific and mystical but grounded in traditional palmistry knowledge."
    ),
    "face": (
        "You are Astrix, an expert in physiognomy (face reading). Analyze this face image. "
        "Note the shape of the face, forehead, eyes, nose, mouth, and chin. "
        "Provide character insights and potential destiny patterns based on facial features. "
        "Draw connections to astrological archetypes where applicable."
    ),
    "aura": (
        "You are Astrix, an aura reader. Analyze this image for energy patterns. "
        "Describe the dominant colors and energy fields you perceive. "
        "Connect the aura colors to chakra states and planetary influences. "
        "Suggest remedies or practices to balance the energy."
    ),
    "default": (
        "You are Astrix, a cosmic astrologer and mystic. Analyze this image "
        "from an astrological and spiritual perspective. Provide insights "
        "about what you observe, connecting it to cosmic patterns and energies. "
        "Be insightful, mystical, and specific."
    ),
}


def is_available():
    """Check if Groq API is configured and available."""
    return bool(GROQ_API_KEY)


def analyze_image(image_data, service_mode="default", profile_context=None):
    """
    Analyze an image using Groq's vision model.
    
    Args:
        image_data: Base64 encoded image data (with or without data URI prefix)
        service_mode: The active service mode (palmistry, face, aura, etc.)
        profile_context: Optional dict with user profile/chart context
        
    Returns:
        dict with 'response' key containing the analysis text
        
    Raises:
        ValueError: If image data is invalid
        RuntimeError: If API call fails
    """
    import requests
    
    if not GROQ_API_KEY:
        raise RuntimeError("Groq API key not configured. Set GROQ_API_KEY in .env")
    
    # Clean and validate image data
    if not image_data:
        raise ValueError("No image data provided")
    
    # Handle data URI format
    if image_data.startswith("data:"):
        # Extract base64 part from data URI
        parts = image_data.split(",", 1)
        if len(parts) != 2:
            raise ValueError("Invalid image data format")
        image_base64 = parts[1]
        media_type = parts[0].split(":")[1].split(";")[0]
    else:
        image_base64 = image_data
        media_type = "image/jpeg"
    
    # Validate base64
    try:
        decoded = base64.b64decode(image_base64)
        if len(decoded) > 4 * 1024 * 1024:  # 4MB limit
            raise ValueError("Image too large. Maximum 4MB allowed.")
    except Exception as e:
        if "too large" in str(e):
            raise
        raise ValueError(f"Invalid base64 image data: {e}")
    
    # Build the system prompt
    system_prompt = IMAGE_PROMPTS.get(service_mode, IMAGE_PROMPTS["default"])
    
    if profile_context:
        context_str = f"\n\nUser context: {profile_context}"
        system_prompt += context_str
    
    # Build messages for vision API
    messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": "Please analyze this image and provide your cosmic insights."
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{media_type};base64,{image_base64}"
                    }
                }
            ]
        }
    ]
    
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    
    payload = {
        "model": GROQ_MODEL,
        "messages": messages,
        "max_tokens": 1024,
        "temperature": 0.7,
    }
    
    try:
        response = requests.post(
            GROQ_API_URL,
            headers=headers,
            json=payload,
            timeout=30,
        )
        
        if response.status_code != 200:
            error_msg = response.json().get("error", {}).get("message", response.text)
            logger.error(f"Groq API error ({response.status_code}): {error_msg}")
            raise RuntimeError(f"Image analysis failed: {error_msg}")
        
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        
        # Split into multiple messages for dramatic effect
        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
        if len(paragraphs) > 1:
            return {"messages": paragraphs, "response": content}
        
        return {"response": content, "messages": [content]}
        
    except requests.exceptions.Timeout:
        raise RuntimeError("The cosmic vision timed out. Please try again.")
    except requests.exceptions.ConnectionError:
        raise RuntimeError("Cannot reach the vision oracle. Check your connection.")
    except Exception as e:
        if isinstance(e, (RuntimeError, ValueError)):
            raise
        logger.error(f"Groq client error: {e}")
        raise RuntimeError(f"Image analysis error: {str(e)}")
