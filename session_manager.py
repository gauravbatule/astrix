import json
import os
import uuid
from datetime import datetime
import logging

logger = logging.getLogger("astro.session")

class SessionManager:
    def __init__(self, storage_dir='data/sessions'):
        self.storage_dir = storage_dir
        if not os.path.exists(storage_dir):
            os.makedirs(storage_dir)
            
    def create_session(self, user_id, service_id):
        session_id = str(uuid.uuid4())
        session_data = {
            "id": session_id,
            "user_id": user_id,
            "service_id": service_id,
            "created_at": datetime.now().isoformat(),
            "messages": []
        }
        self._save_session(session_id, session_data)
        return session_id
        
    def add_message(self, session_id, role, content):
        session = self.get_session(session_id)
        if session:
            message = {
                "id": str(uuid.uuid4()),
                "role": role,
                "content": content,
                "timestamp": datetime.now().isoformat()
            }
            session['messages'].append(message)
            self._save_session(session_id, session)
            return message
        return None
        
    def get_session(self, session_id):
        filepath = os.path.join(self.storage_dir, f"{session_id}.json")
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading session {session_id}: {e}")
        return None
        
    def get_user_sessions(self, user_id):
        sessions = []
        for filename in os.listdir(self.storage_dir):
            if filename.endswith('.json'):
                try:
                    with open(os.path.join(self.storage_dir, filename), 'r') as f:
                        data = json.load(f)
                        if data.get('user_id') == user_id:
                            sessions.append({
                                "id": data['id'],
                                "service_id": data['service_id'],
                                "created_at": data['created_at'],
                                "preview": data['messages'][0]['content'] if data['messages'] else "New Conversation"
                            })
                except Exception:
                    continue
        # Sort by date desc
        return sorted(sessions, key=lambda x: x['created_at'], reverse=True)
        
    def _save_session(self, session_id, data):
        filepath = os.path.join(self.storage_dir, f"{session_id}.json")
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
