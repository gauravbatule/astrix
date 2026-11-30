import os
import json
import time
import logging
import re
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from uuid import uuid4
import copy
from flask import Flask, jsonify, request, send_from_directory
import requests
from dotenv import load_dotenv

# Load environment variables from .env (repo root fallback)
BASE_DIR = Path(__file__).resolve().parent
ENV_CANDIDATES = [BASE_DIR / ".env", BASE_DIR.parent / ".env"]
loaded_env = False
for env_path in ENV_CANDIDATES:
    if env_path.exists():
        load_dotenv(env_path)
        loaded_env = True
        break

if not loaded_env:
    load_dotenv()

# Import new modules
from engines import vedic
from storage import create_bin, read_bin, update_bin
from knowledge import kb
from session_manager import SessionManager
import groq_client
import vision_client
import rag_engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("astro.app")

app = Flask(__name__, static_folder="static", static_url_path="/static")

# Initialize Session Manager
session_manager = SessionManager()

# Initialize RAG index (non-blocking, loads cached if available)
try:
    rag_chunks = rag_engine.build_index()
    if rag_chunks > 0:
        logger.info(f"RAG engine ready: {rag_chunks} chunks indexed")
    else:
        logger.info("RAG engine ready (no PDFs in data/books/ yet)")
except Exception as e:
    logger.warning(f"RAG engine init failed: {e}")

# Groq Configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_CHAT_MODEL = os.getenv("GROQ_CHAT_MODEL", "llama-3.3-70b-versatile")
GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"

# NVIDIA NIM Configuration (PRIMARY — large models)
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
NVIDIA_API_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
NVIDIA_TEXT_MODELS = [
    "moonshotai/kimi-k2.5",
    "deepseek-ai/deepseek-r1",
    "meta/llama-3.3-70b-instruct",
    "google/gemma-3-27b-it",
]
NVIDIA_VISION_MODELS = [
    "moonshotai/kimi-k2.5",
    "microsoft/phi-4-multimodal-instruct",
    "google/gemma-3-27b-it",
]

# OpenRouter (FALLBACK)
PRIMARY_MODEL = os.getenv("OPENROUTER_MODEL", "google/gemma-3-4b-it:free")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
APP_URL = os.getenv("APP_URL", "http://localhost:5000")  # Required by OpenRouter

# Rate limiting knobs
RATE_LIMIT = int(os.getenv("CHAT_RATE_LIMIT", 5))
RATE_WINDOW = int(os.getenv("CHAT_RATE_WINDOW", 3600)) # seconds
ONBOARD_RATE_LIMIT = int(os.getenv("ONBOARD_RATE_LIMIT", 3))
ONBOARD_WINDOW = int(os.getenv("ONBOARD_RATE_WINDOW", 3600))
CHAT_HISTORY_LIMIT = int(os.getenv("CHAT_HISTORY_LIMIT", 50))

# Rate Limiting (Simple In-Memory)
# Map: user_id -> list of timestamps
request_history = {}

# IP Rate Limiting for Onboarding
ip_request_history = {}

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PIN_REGEX = re.compile(r"^\d{4}$")
SUPPORTED_SERVICE_MODES = {
    "vedic",
    "kp",
    "lal_kitab",
    "nadi",
    "numerology",
    "tarot",
    "aura",
    "dreams",
    "palmistry",
    "mole",
    "face",
}

def check_ip_rate_limit(ip):
    now = time.time()
    history = ip_request_history.get(ip, [])
    history = [t for t in history if now - t < ONBOARD_WINDOW]
    ip_request_history[ip] = history
    
    if len(history) >= ONBOARD_RATE_LIMIT:
        return False, ONBOARD_WINDOW - (now - history[0])
    
    history.append(now)
    ip_request_history[ip] = history
    return True, 0

def check_user_rate_limit(user_key):
    now = time.time()
    history = request_history.get(user_key, [])
    history = [t for t in history if now - t < RATE_WINDOW]
    request_history[user_key] = history

    if len(history) >= RATE_LIMIT:
        wait = RATE_WINDOW - (now - history[0])
        return False, max(1, int(wait))

    history.append(now)
    request_history[user_key] = history
    return True, 0

# Input Validation Functions
def validate_coordinates(lat, lon):
    """Validate latitude and longitude ranges"""
    try:
        lat_float = float(lat)
        lon_float = float(lon)
        if not (-90 <= lat_float <= 90):
            return False, "Latitude must be between -90 and 90"
        if not (-180 <= lon_float <= 180):
            return False, "Longitude must be between -180 and 180"
        return True, (lat_float, lon_float)
    except (ValueError, TypeError):
        return False, "Invalid coordinate format"

def validate_date(date_str):
    """Validate date format and reasonable range"""
    try:
        date_obj = datetime.strptime(date_str, "%Y-%m-%d")
        if not (datetime(1900, 1, 1) <= date_obj <= datetime(2100, 12, 31)):
            return False, "Birth date must be between 1900 and 2100"
        return True, date_str
    except ValueError:
        return False, "Invalid date format. Use YYYY-MM-DD"

def validate_time(time_str):
    """Validate time format"""
    try:
        # Support both HH:MM and HH:MM:SS formats
        if len(time_str.split(':')) == 2:
            datetime.strptime(time_str, "%H:%M")
        else:
            datetime.strptime(time_str, "%H:%M:%S")
        return True, time_str
    except ValueError:
        return False, "Invalid time format. Use HH:MM or HH:MM:SS"

def sanitize_string(text, max_length=200):
    """Sanitize and limit string length"""
    if not text or not isinstance(text, str):
        return ""
    # Remove any null bytes and limit length
    sanitized = text.replace('\x00', '').strip()
    return sanitized[:max_length]

def hash_pin(pin):
    return hashlib.sha256(pin.encode('utf-8')).hexdigest()

def validate_email(email):
    if not email:
        return False, "Email is required"
    sanitized = sanitize_string(email.lower(), max_length=120)
    if not EMAIL_REGEX.match(sanitized):
        return False, "Enter a valid email"
    return True, sanitized

def validate_pin(pin):
    if not pin:
        return False, "Security PIN is required"
    pin_str = sanitize_string(pin, max_length=8)
    if not PIN_REGEX.match(pin_str):
        return False, "PIN must be 4 digits"
    return True, pin_str

def scrub_profile(profile):
    if not profile:
        return None
    safe_profile = copy.deepcopy(profile)
    if safe_profile.get("login"):
        safe_profile["login"].pop("pin_hash", None)
    return safe_profile

def append_chat_history(profile_id, profile, user_message, ai_message, service_mode):
    if not profile_id or not profile:
        return
    try:
        history = profile.setdefault("chat_history", [])
        history.append({
            "id": str(uuid4()),
            "service_mode": service_mode,
            "user": user_message,
            "assistant": ai_message,
            "timestamp": datetime.utcnow().isoformat()
        })
        if len(history) > CHAT_HISTORY_LIMIT:
            profile["chat_history"] = history[-CHAT_HISTORY_LIMIT:]
        update_bin(profile_id, profile)
    except Exception as e:
        logger.warning(f"Failed to persist chat history to JSONBin for {profile_id}: {e}")

def record_login_activity(profile_id, profile):
    if not profile_id or not profile:
        return
    login_info = profile.get("login")
    if not login_info:
        return
    login_info["last_login_at"] = datetime.utcnow().isoformat()
    try:
        update_bin(profile_id, profile)
    except Exception as e:
        logger.warning(f"Failed to update login metadata for {profile_id}: {e}")

def check_and_update_questions(profile_id, profile, decrement=True):
    """
    Check if user has questions remaining and update daily limits.
    Returns: (has_questions: bool, remaining: int, limit: int)
    """
    if not profile:
        return False, 0, 5

    today = datetime.now().date().isoformat()
    last_reset = profile.get("last_reset", "")
    should_persist = False

    # Reset daily questions if new day
    if last_reset != today:
        profile["questions_today"] = 0
        profile["last_reset"] = today
        # Keep bonus questions from referrals
        base_limit = 5
        bonus = profile.get("bonus_questions", 0)
        profile["questions_remaining"] = base_limit + bonus
        should_persist = True

    remaining = profile.get("questions_remaining", 5)
    limit = 5 + profile.get("bonus_questions", 0)

    if remaining <= 0:
        if should_persist:
            try:
                update_bin(profile_id, profile)
            except Exception as e:
                logger.warning(f"Failed to persist daily reset for {profile_id}: {e}")
        return False, 0, limit

    if decrement:
        profile["questions_remaining"] = remaining - 1
        profile["questions_today"] = profile.get("questions_today", 0) + 1
        remaining = profile["questions_remaining"]
        should_persist = True

    if should_persist:
        try:
            update_bin(profile_id, profile)
        except Exception as e:
            logger.warning(f"Failed to update question count for {profile_id}: {e}")

    return True, remaining, limit

@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")

@app.route("/api/onboard", methods=["POST"])
def onboard():
    """
    Mandatory onboarding. Calculates chart, saves to JSONBin, returns Profile ID.
    """
    # Rate Limit Check
    ip = request.remote_addr
    allowed, wait_time = check_ip_rate_limit(ip)
    if not allowed:
        return jsonify({
            "error": "Too many onboarding attempts",
            "message": f"Please wait {int(wait_time//60)} minutes before creating a new profile."
        }), 429

    data = request.json or {}
    
    # Validate and sanitize inputs
    name = sanitize_string(data.get("name"), max_length=100)
    if not name:
        return jsonify({"error": "Name is required"}), 400

    # Optional referral code
    referral_code = sanitize_string(data.get("referral_code", ""), max_length=20)
    
    birth_date = data.get("birth_date")
    valid_date, date_result = validate_date(birth_date)
    if not valid_date:
        return jsonify({"error": date_result}), 400
    birth_date = date_result
    
    birth_time = data.get("birth_time")
    valid_time, time_result = validate_time(birth_time)
    if not valid_time:
        return jsonify({"error": time_result}), 400
    birth_time = time_result
    
    lat = data.get("lat")
    lon = data.get("lon")
    valid_coords, coords_result = validate_coordinates(lat, lon)
    if not valid_coords:
        return jsonify({"error": coords_result}), 400
    lat, lon = coords_result
    place_label = sanitize_string(data.get("place_label"), max_length=120)
    timezone_offset_min = data.get("timezone_offset_min", 0)
    try:
        timezone_offset_min = int(timezone_offset_min)
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid timezone offset"}), 400
    if timezone_offset_min < -840 or timezone_offset_min > 840:
        return jsonify({"error": "Timezone offset out of range"}), 400
    
    try:
        # 1. Calculate chart using client-supplied timezone offset (minutes from UTC)
        chart = vedic.calculate_chart(
            birth_date,
            birth_time,
            lat,
            lon,
            timezone_offset_min=timezone_offset_min,
        )
        
        # 2. Create Profile Data (Simplified - No Email/PIN)
        from referral import ReferralManager
        referral_mgr = ReferralManager()
        
        profile = {
            "name": name,
            "birth_details": {
                "date": birth_date,
                "time": birth_time,
                "lat": lat,
                "lon": lon,
                "place_label": place_label
            },
            "chart": chart,
            "created_at": datetime.now().isoformat(),
            "chat_history": [],
            "questions_remaining": 5,  # Daily limit
            "questions_today": 0,
            "last_reset": datetime.now().date().isoformat()
        }
        
        # 3. Save to Cloud (JSONBin)
        bin_resp = create_bin(profile, name=f"Astrix Profile - {name}")
        if not bin_resp:
            return jsonify({"error": "Failed to save profile"}), 500
            
        bin_id = bin_resp.get("metadata", {}).get("id")
        if not bin_id:
            return jsonify({"error": "Profile storage error"}), 500

        # 4. Initialize referral code
        referral_code_generated = referral_mgr.init_referral_code(bin_id)
        profile["referral_code"] = referral_code_generated
        
        # 5. Apply referral if provided
        referral_message = None
        if referral_code:
            success, message, referrer_id = referral_mgr.apply_referral(referral_code, bin_id, name)
            referral_message = message
            if success:
                # Bonus for new user too!
                profile["questions_remaining"] += 2
                if referrer_id:
                    try:
                        ref_profile = read_bin(referrer_id) or {}
                        ref_profile["bonus_questions"] = ref_profile.get("bonus_questions", 0) + 5
                        ref_profile["questions_remaining"] = ref_profile.get("questions_remaining", 5) + 5
                        update_bin(referrer_id, ref_profile)
                    except Exception as e:
                        logger.warning(f"Failed to sync referrer bonus for {referrer_id}: {e}")
        
        # 6. Save profile with referral data
        profile["profile_id"] = bin_id
        try:
            update_bin(bin_id, profile)
        except Exception as e:
            logger.warning(f"Unable to store profile_id for {bin_id}: {e}")
        
        response_data = {
            "profile_id": bin_id,
            "profile": scrub_profile(profile),
            "referral_code": referral_code_generated,
            "message": "Welcome to Astrix! Share your referral code to earn more questions."
        }
        
        if referral_message:
            response_data["referral_status"] = referral_message
        
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Onboarding failed: {e}")
        # Don't expose internal error details
        return jsonify({"error": "An error occurred during onboarding. Please try again."}), 500

@app.route("/api/profile/<bin_id>", methods=["GET"])
def get_profile(bin_id):
    data = read_bin(bin_id)
    if not data:
        return jsonify({"error": "Profile not found"}), 404
    safe = scrub_profile(data)
    birth = safe.get("birth_details", {}) if safe else {}
    if safe is not None:
        safe.setdefault("birth_date", birth.get("date"))
        safe.setdefault("birth_time", birth.get("time"))
        safe.setdefault("place_label", birth.get("place_label"))
    return jsonify(safe)

@app.route("/api/referral/stats", methods=["GET"])
def get_referral_stats():
    """Get referral statistics for a profile"""
    profile_id = request.args.get("profile_id")
    if not profile_id:
        return jsonify({"error": "Profile ID required"}), 400
    
    from referral import ReferralManager
    referral_mgr = ReferralManager()
    stats = referral_mgr.get_referral_stats(profile_id)
    
    # Map to expected frontend structure
    return jsonify({
        "referral_code": stats.get("referral_code", ""),
        "total_referrals": stats.get("successful_referrals", 0),
        "bonus_earned": stats.get("bonus_questions", 0),
        "referred_users": len(stats.get("referred_users", []))
    })

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json or {}
    raw_message = data.get("message")
    message = sanitize_string(raw_message, max_length=500)
    profile_id = sanitize_string(data.get("profile_id"), max_length=64)
    service_mode = sanitize_string(data.get("service_mode", "vedic"), max_length=50) or "vedic"
    service_mode = service_mode.strip().lower().replace(" ", "_")
    if service_mode not in SUPPORTED_SERVICE_MODES:
        service_mode = "vedic"
    language = sanitize_string(data.get("language", "hinglish"), max_length=20) or "hinglish"
    session_id = sanitize_string(data.get("session_id"), max_length=64)
    user_id = sanitize_string(data.get("user_id"), max_length=64)
    service_id = sanitize_string(data.get("service_id", service_mode), max_length=50) or service_mode

    if not message:
        return jsonify({"error": "A question is required"}), 400
    if not profile_id:
        return jsonify({"error": "Profile ID required"}), 401
    
    # Load Profile FIRST
    profile = read_bin(profile_id)
    if not profile:
        return jsonify({"error": "Invalid Profile"}), 404

    # Chat rate limit (per user/profile key)
    rate_key = user_id or profile_id or request.remote_addr or "anonymous"
    allowed, wait_seconds = check_user_rate_limit(rate_key)
    if not allowed:
        return jsonify({
            "error": "Rate limit exceeded",
            "message": f"Please wait {wait_seconds} seconds before sending another question."
        }), 429
    
    # Create session if needed
    if not session_id and user_id:
        session_id = session_manager.create_session(user_id, service_id)
        
    # Save User Message
    if session_id:
        session_manager.add_message(session_id, 'user', message)
        
    # Check daily question limit without decrementing on provider failure
    has_questions, remaining, limit = check_and_update_questions(profile_id, profile, decrement=False)
    if not has_questions:
        return jsonify({
            "error": "Daily question limit reached",
            "message": f"You've used all {limit} questions today. Share your referral code to earn more questions!",
            "limit": limit,
            "remaining": 0
        }), 429
        
    chart = profile.get("chart", {})
    
    # Smart Context Retrieval with source metadata
    context_bundle = kb.get_relevant_context_bundle(message, chart, service_mode)
    context_text = context_bundle.get("context", "")
    knowledge_topics = context_bundle.get("topics", [])
    knowledge_sources = context_bundle.get("sources", [])

    # Calculate Transits if "horoscope", "today", "future", or "transit" is mentioned
    transit_text = ""
    lower_msg = message.lower()
    if any(k in lower_msg for k in ["horoscope", "today", "tomorrow", "future", "transit", "prediction"]):
        try:
            transits = vedic.calculate_transits(chart)
            if transits:
                transit_lines = []
                for t in transits:
                    transit_lines.append(f"- {t['planet']} is transiting {t['transit_sign']} ({t['house_from_moon']}th from Moon)")
                transit_text = "\nCURRENT PLANETARY TRANSITS (Gochara):\n" + "\n".join(transit_lines) + "\n"
        except Exception as e:
            logger.error(f"Transit calculation failed in chat: {e}")

    topic_text = ", ".join(knowledge_topics) if knowledge_topics else "general"
    source_lines = []
    for source in knowledge_sources[:5]:
        source_name = source.get("source", "Reference")
        source_ref = source.get("reference", "")
        source_lines.append(f"- {source_name}: {source_ref}")
    source_text = "\n".join(source_lines) if source_lines else "- Internal knowledge tables"
    
    # Construct System Prompt
    lang_instruction = (
        "You are Astrix. Speak in a mix of Hindi and English (Hinglish). Example: 'Tumhara Jupiter strong hai, but thoda care karna padega.'"
        if language == "hinglish" else
        "You are Astrix. Speak in pure, elegant English."
    )

    # RAG context from PDF books
    rag_context = ""
    try:
        rag_context = rag_engine.get_context_for_prompt(message, max_chars=2500)
    except Exception as e:
        logger.warning(f"RAG search failed: {e}")

    system_prompt = (
        f"{lang_instruction}\n"
        f"Mode: {service_mode.upper()}\n"
        f"Detected user topics: {topic_text}\n"
        f"Source Trail:\n{source_text}\n\n"
        f"Context from Authorities:\n{context_text}\n\n"
        f"{transit_text}"
        f"{rag_context}\n"
        "User Chart Summary:\n"
        f"Ascendant: {chart.get('ascendant', {}).get('zodiac_sign')}\n"
        f"Moon: {chart.get('planets', {}).get('Moon', {}).get('zodiac_sign')}\n"
        f"Sun: {chart.get('planets', {}).get('Sun', {}).get('zodiac_sign')}\n\n"
        "RULES:\n"
        "1. Be mystical but practical.\n"
        "2. Keep answers concise (max 3-4 sentences).\n"
        "3. Use Context from Authorities, Source Trail, and REFERENCE KNOWLEDGE FROM BOOKS as your factual basis.\n"
        "4. When citing book knowledge, mention the source book name.\n"
        "5. If the user asks about a specific topic (e.g., marriage), ONLY discuss that. Do not give a full reading.\n"
    )

    # Call AI API — Multi-provider fallback chain: NVIDIA NIM → Groq → OpenRouter
    ai_text = None
    last_error = None
    messages_payload = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": message}
    ]

    # 1. Try NVIDIA NIM (large models first)
    if NVIDIA_API_KEY and not ai_text:
        for model in NVIDIA_TEXT_MODELS:
            try:
                logger.info(f"Trying NVIDIA NIM model: {model}")
                resp = requests.post(
                    NVIDIA_API_URL,
                    headers={
                        "Authorization": f"Bearer {NVIDIA_API_KEY}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": model,
                        "messages": messages_payload,
                        "temperature": 0.7,
                        "max_tokens": 1024,
                    },
                    timeout=45
                )
                if resp.status_code == 200:
                    ai_text = resp.json()["choices"][0]["message"]["content"]
                    logger.info(f"NVIDIA NIM success with {model}")
                    break
                else:
                    logger.warning(f"NVIDIA {model} returned {resp.status_code}: {resp.text[:200]}")
            except Exception as e:
                logger.warning(f"NVIDIA {model} failed: {e}")
                last_error = e

    # 2. Fallback: Groq
    if not ai_text and GROQ_API_KEY:
        try:
            logger.info("Falling back to Groq")
            resp = requests.post(
                GROQ_CHAT_URL,
                headers={
                    "Authorization": f"Bearer {GROQ_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": GROQ_CHAT_MODEL,
                    "messages": messages_payload,
                    "temperature": 0.7,
                    "max_tokens": 1024
                },
                timeout=30
            )
            if resp.status_code == 200:
                ai_text = resp.json()["choices"][0]["message"]["content"]
                logger.info("Groq success")
        except Exception as e:
            logger.warning(f"Groq failed: {e}")
            last_error = e

    # 3. Fallback: OpenRouter
    if not ai_text and OPENROUTER_API_KEY:
        try:
            logger.info("Falling back to OpenRouter")
            resp = requests.post(
                OPENROUTER_URL,
                headers={
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                    "HTTP-Referer": APP_URL,
                    "X-Title": "Astrix Astrology App",
                    "Content-Type": "application/json"
                },
                json={
                    "model": PRIMARY_MODEL,
                    "messages": messages_payload,
                    "temperature": 0.7,
                    "max_tokens": 1024
                },
                timeout=30
            )
            if resp.status_code == 200:
                ai_text = resp.json()["choices"][0]["message"]["content"]
                logger.info("OpenRouter success")
        except Exception as e:
            logger.warning(f"OpenRouter failed: {e}")
            last_error = e

    if not ai_text:
        error_msg = f"All AI providers failed. Last error: {last_error}" if last_error else "No AI service configured"
        logger.error(error_msg)
        return jsonify({"error": "Unable to process your request. Please try again."}), 503

    # Decrement only after a successful AI response
    has_questions, remaining, limit = check_and_update_questions(profile_id, profile, decrement=True)
    if not has_questions:
        return jsonify({
            "error": "Daily question limit reached",
            "message": f"You've used all {limit} questions today. Share your referral code to earn more questions!",
            "limit": limit,
            "remaining": 0
        }), 429

    # Save AI Message
    if session_id:
        session_manager.add_message(session_id, 'assistant', ai_text)

    append_chat_history(profile_id, profile, message, ai_text, service_mode)

    return jsonify({
        "response": ai_text,
        "session_id": session_id,
        "remaining": remaining,
        "total_limit": limit,
        "knowledge_topics": knowledge_topics,
        "knowledge_sources": knowledge_sources[:5],
    })

@app.route("/api/history", methods=["GET"])
def get_history():
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"error": "User ID required"}), 400
    
    sessions = session_manager.get_user_sessions(user_id)
    return jsonify(sessions)

@app.route("/api/history/<session_id>", methods=["GET"])
def get_session(session_id):
    session = session_manager.get_session(session_id)
    if not session:
        return jsonify({"error": "Session not found"}), 404
    return jsonify(session)

@app.route("/admin")
def admin():
    return send_from_directory(app.static_folder, "admin.html")

@app.route("/api/admin/stats", methods=["GET"])
def admin_stats():
    # In a real app, we would aggregate data from DB
    # For now, we return some mock stats + real session counts
    try:
        # Count total sessions files
        session_count = len([name for name in os.listdir('data/sessions') if name.endswith('.json')]) if os.path.exists('data/sessions') else 0
    except:
        session_count = 0
        
    return jsonify({
        "total_users": 150 + session_count, # Mock base + real
        "api_calls_today": 1200 + (session_count * 5),
        "active_now": 4
    })

@app.route("/api/analyze-image", methods=["POST"])
def analyze_image():
    """Analyze an uploaded image using NVIDIA NIM vision models, with Groq fallback."""
    # Check if any vision provider is available
    has_nvidia = bool(NVIDIA_API_KEY)
    has_groq = groq_client.is_available()
    
    if not has_nvidia and not has_groq:
        return jsonify({"error": "Image analysis not configured. Set NVIDIA_API_KEY or GROQ_API_KEY."}), 503
    
    data = request.get_json(force=True)
    image_data = data.get("image")
    profile_id = data.get("profile_id", "")
    service_mode = data.get("service_mode", "default")
    
    if not image_data:
        return jsonify({"error": "No image provided"}), 400
    
    # Build profile context if available
    additional_context = ""
    if profile_id:
        profile = read_bin(profile_id)
        if profile:
            additional_context = f"User: {profile.get('name', '')}. Chart: {str(profile.get('chart', {}).get('planets', {}))[:500]}"
    
    # Map service_mode to reading_type for vision_client
    reading_type_map = {
        "palmistry": "palm", "face": "face", "mole": "face",
        "aura": "palm", "default": "palm"
    }
    reading_type = reading_type_map.get(service_mode, "palm")
    
    try:
        # Try vision_client (NVIDIA NIM) first
        if has_nvidia:
            try:
                result = vision_client.analyze_image(image_data, reading_type, additional_context)
                return jsonify(result)
            except Exception as e:
                logger.warning(f"vision_client failed, trying groq_client: {e}")
        
        # Fallback to groq_client
        if has_groq:
            profile_context = {"name": additional_context} if additional_context else None
            result = groq_client.analyze_image(image_data, service_mode, profile_context)
            return jsonify(result)
        
        return jsonify({"error": "All vision providers failed."}), 502
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 502
    except Exception as e:
        logger.error(f"Image analysis error: {e}")
        return jsonify({"error": "An unexpected error occurred during image analysis."}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
