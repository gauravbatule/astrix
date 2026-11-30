# Referral System for Astrix
import json
import os
from datetime import datetime
from pathlib import Path

class ReferralManager:
    def __init__(self, data_dir="data/referrals"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_referral_code(self, profile_id):
        """Generate a unique referral code from profile ID"""
        # Simple format: ASTRIX + first 6 chars of profile ID
        return f"ASTRIX{profile_id[:6].upper()}"
    
    def get_referral_file(self, profile_id):
        """Get path to referral data file for a profile"""
        return self.data_dir / f"{profile_id}_referrals.json"
    
    def get_referral_stats(self, profile_id):
        """Get referral statistics for a profile"""
        file_path = self.get_referral_file(profile_id)
        
        if not file_path.exists():
            return {
                "referral_code": self.generate_referral_code(profile_id),
                "successful_referrals": 0,
                "bonus_questions": 0,
                "referred_users": []
            }
        
        try:
            with open(file_path, 'r') as f:
                return json.load(f)
        except:
            return {
                "referral_code": self.generate_referral_code(profile_id),
                "successful_referrals": 0,
                "bonus_questions": 0,
                "referred_users": []
            }
    
    def apply_referral(self, referrer_code, new_user_id, new_user_name="Anonymous"):
        """
        Apply a referral code when a new user signs up.
        Awards 5 bonus questions to the referrer.
        
        Returns: (success: bool, message: str, referrer_id: str or None)
        """
        # Extract profile ID from referral code
        if not referrer_code.startswith("ASTRIX") or len(referrer_code) < 12:
            return False, "Invalid referral code format", None
        
        # Find referrer by searching all referral files
        referrer_id = None
        for file_path in self.data_dir.glob("*_referrals.json"):
            try:
                with open(file_path, 'r') as f:
                    data = json.load(f)
                    if data.get("referral_code") == referrer_code:
                        referrer_id = file_path.stem.replace("_referrals", "")
                        break
            except:
                continue
        
        if not referrer_id:
            # Try to extract from code format
            potential_id = referrer_code.replace("ASTRIX", "").lower()
            # Search for partial match
            for file_path in self.data_dir.parent.parent.glob("data/profiles/*.json"):
                if file_path.stem.startswith(potential_id):
                    referrer_id = file_path.stem
                    break
        
        if not referrer_id:
            return False, "Referral code not found", None
        
        # Don't allow self-referral
        if referrer_id == new_user_id:
            return False, "Cannot use your own referral code", None
        
        # Load or create referrer's stats
        stats = self.get_referral_stats(referrer_id)
        
        # Check if this user was already referred
        already_referred = any(
            (entry.get("user_id") == new_user_id) if isinstance(entry, dict) else (entry == new_user_id)
            for entry in stats.get("referred_users", [])
        )
        if already_referred:
            return False, "This account was already counted for this referral", None
        
        # Award bonus
        stats["successful_referrals"] = stats.get("successful_referrals", 0) + 1
        stats["bonus_questions"] = stats.get("bonus_questions", 0) + 5
        stats["referred_users"] = stats.get("referred_users", [])
        stats["referred_users"].append({
            "user_id": new_user_id,
            "name": new_user_name,
            "referred_at": datetime.utcnow().isoformat()
        })
        
        # Save updated stats
        file_path = self.get_referral_file(referrer_id)
        with open(file_path, 'w') as f:
            json.dump(stats, f, indent=2)
        
        return True, f"Referral applied! {stats['successful_referrals']} friends referred.", referrer_id
    
    def init_referral_code(self, profile_id):
        """Initialize referral code for a new profile"""
        stats = self.get_referral_stats(profile_id)
        file_path = self.get_referral_file(profile_id)
        
        with open(file_path, 'w') as f:
            json.dump(stats, f, indent=2)
        
        return stats["referral_code"]
