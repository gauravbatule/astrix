import os
import json
import requests
import logging

import uuid

logger = logging.getLogger("astro.storage")

JSONBIN_API_KEY = os.getenv("JSONBIN_API_KEY")
JSONBIN_ACCESS_KEY = os.getenv("JSONBIN_ACCESS_KEY")
JSONBIN_BASE_URL = "https://api.jsonbin.io/v3/b"

LOCAL_STORAGE_DIR = os.path.join(os.path.dirname(__file__), "data", "profiles")

def ensure_local_storage():
    if not os.path.exists(LOCAL_STORAGE_DIR):
        os.makedirs(LOCAL_STORAGE_DIR)

def get_headers(access_key=None):
    headers = {
        "Content-Type": "application/json",
        "X-Master-Key": JSONBIN_API_KEY
    }
    if access_key:
        headers["X-Access-Key"] = access_key
    elif JSONBIN_ACCESS_KEY:
        headers["X-Access-Key"] = JSONBIN_ACCESS_KEY
    return headers

def save_local(data, bin_id=None):
    ensure_local_storage()
    if not bin_id:
        bin_id = str(uuid.uuid4())
    
    file_path = os.path.join(LOCAL_STORAGE_DIR, f"{bin_id}.json")
    try:
        with open(file_path, 'w') as f:
            json.dump({"record": data, "metadata": {"id": bin_id}}, f, indent=2)
        return {"metadata": {"id": bin_id}, "record": data}
    except Exception as e:
        logger.error(f"Failed to save locally: {e}")
        return None

def read_local(bin_id):
    file_path = os.path.join(LOCAL_STORAGE_DIR, f"{bin_id}.json")
    if os.path.exists(file_path):
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            return data.get("record")
        except Exception as e:
            logger.error(f"Failed to read local file: {e}")
            return None
    return None

def create_bin(data, name="User Profile", private=True):
    """Creates a new bin in JSONBin.io or locally if keys missing"""
    # Fallback to local storage if no API key
    if not JSONBIN_API_KEY:
        logger.info("No JSONBin API key found. Using local storage.")
        return save_local(data)

    url = JSONBIN_BASE_URL
    headers = get_headers()
    headers["X-Bin-Private"] = "true" if private else "false"
    headers["X-Bin-Name"] = name
    
    try:
        resp = requests.post(url, json=data, headers=headers, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        logger.error(f"Failed to create bin (falling back to local): {e}")
        return save_local(data)

def read_bin(bin_id):
    """Reads a bin from JSONBin.io or locally"""
    # Try local first if it looks like a UUID (local ID) or if no key
    if not JSONBIN_API_KEY or len(bin_id) == 36: # Simple UUID check
        local_data = read_local(bin_id)
        if local_data:
            return local_data

    url = f"{JSONBIN_BASE_URL}/{bin_id}"
    headers = get_headers()
    
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        return resp.json().get("record")
    except Exception as e:
        logger.error(f"Failed to read bin {bin_id}: {e}")
        # Fallback to local just in case
        return read_local(bin_id)

def update_bin(bin_id, data):
    """Updates an existing bin"""
    # Try local update if ID exists locally
    if read_local(bin_id):
        return save_local(data, bin_id)

    if not JSONBIN_API_KEY:
        return save_local(data, bin_id)

    url = f"{JSONBIN_BASE_URL}/{bin_id}"
    headers = get_headers()
    
    try:
        resp = requests.put(url, json=data, headers=headers, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        logger.error(f"Failed to update bin {bin_id}: {e}")
        return save_local(data, bin_id)
