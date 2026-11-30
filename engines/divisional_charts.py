"""
Divisional Charts (Varga Charts) Calculator for Vedic Astrology
Supports all 16 standard divisional charts from D-1 to D-60
"""

import logging

logger = logging.getLogger("astro.engine.divisional")

class DivisionalChartCalculator:
    """
    Calculates divisional charts (vargas) for Vedic astrology.
    Each divisional chart divides the zodiac sign into specific parts.
    """

    SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
             "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]

    # Sign classifications
    MOVABLE_SIGNS = [0, 3, 6, 9]  # Aries, Cancer, Libra, Capricorn
    FIXED_SIGNS = [1, 4, 7, 10]   # Taurus, Leo, Scorpio, Aquarius
    DUAL_SIGNS = [2, 5, 8, 11]    # Gemini, Virgo, Sagittarius, Pisces

    @staticmethod
    def normalize_angle(angle):
        """Normalize angle to 0-360 range"""
        return angle % 360

    @staticmethod
    def get_sign_index(longitude):
        """Get sign index (0-11) from longitude"""
        return int(longitude / 30) % 12

    @staticmethod
    def get_degree_in_sign(longitude):
        """Get degree within sign (0-30)"""
        return longitude % 30

    def calculate_d1(self, longitude):
        """D-1: Rasi Chart (Main Birth Chart) - 1 division per sign"""
        return self.get_sign_index(longitude)

    def calculate_d2(self, longitude):
        """D-2: Hora Chart (Wealth) - 2 divisions of 15° each"""
        sign_idx = self.get_sign_index(longitude)
        degree = self.get_degree_in_sign(longitude)

        # Odd signs: 0-15° = Leo, 15-30° = Cancer
        # Even signs: 0-15° = Cancer, 15-30° = Leo
        if sign_idx % 2 == 0:  # Odd sign (Aries=0, Gemini=2, etc.)
            return 4 if degree < 15 else 3  # Leo : Cancer
        else:  # Even sign
            return 3 if degree < 15 else 4  # Cancer : Leo

    def calculate_d3(self, longitude):
        """D-3: Drekkana Chart (Siblings) - 3 divisions of 10° each"""
        sign_idx = self.get_sign_index(longitude)
        degree = self.get_degree_in_sign(longitude)

        # Each 10° part counted from the sign
        part = int(degree / 10)  # 0, 1, or 2
        return (sign_idx + part * 4) % 12

    def calculate_d4(self, longitude):
        """D-4: Chaturthamsa Chart (Property/Fortune) - 4 divisions of 7.5° each"""
        sign_idx = self.get_sign_index(longitude)
        degree = self.get_degree_in_sign(longitude)

        part = int(degree / 7.5)  # 0, 1, 2, or 3
        return (sign_idx + part * 3) % 12

    def calculate_d7(self, longitude):
        """D-7: Saptamsa Chart (Children/Progeny) - 7 divisions of 4.285° each"""
        sign_idx = self.get_sign_index(longitude)
        degree = self.get_degree_in_sign(longitude)

        part = int(degree / (30/7))  # 7 parts

        if sign_idx % 2 == 0:  # Odd signs
            return (sign_idx + part) % 12
        else:  # Even signs
            return (sign_idx + 6 + part) % 12

    def calculate_d9(self, longitude):
        """D-9: Navamsa Chart (Marriage/Dharma) - 9 divisions of 3.333° each"""
        navamsa_arc = 30 / 9  # 3.333...
        abs_nav_index = int(longitude / navamsa_arc)
        return abs_nav_index % 12

    def calculate_d10(self, longitude):
        """D-10: Dasamsa Chart (Career/Profession) - 10 divisions of 3° each"""
        sign_idx = self.get_sign_index(longitude)
        degree = self.get_degree_in_sign(longitude)

        part = int(degree / 3)  # 0-9

        if sign_idx % 2 == 0:  # Odd signs
            return (sign_idx + part) % 12
        else:  # Even signs
            return (sign_idx + 8 + part) % 12

    def calculate_d12(self, longitude):
        """D-12: Dwadasamsa Chart (Parents) - 12 divisions of 2.5° each"""
        sign_idx = self.get_sign_index(longitude)
        degree = self.get_degree_in_sign(longitude)

        part = int(degree / 2.5)  # 0-11
        return (sign_idx + part) % 12

    def calculate_d16(self, longitude):
        """D-16: Shodasamsa Chart (Vehicles/Comforts) - 16 divisions of 1.875° each"""
        sign_idx = self.get_sign_index(longitude)
        degree = self.get_degree_in_sign(longitude)

        part = int(degree / 1.875)  # 0-15

        # For movable signs start from Aries
        if sign_idx in self.MOVABLE_SIGNS:
            start = 0  # Aries
        # For fixed signs start from Leo
        elif sign_idx in self.FIXED_SIGNS:
            start = 4  # Leo
        # For dual signs start from Sagittarius
        else:
            start = 8  # Sagittarius

        return (start + part) % 12

    def calculate_d20(self, longitude):
        """D-20: Vimsamsa Chart (Spiritual Pursuits) - 20 divisions of 1.5° each"""
        sign_idx = self.get_sign_index(longitude)
        degree = self.get_degree_in_sign(longitude)

        part = int(degree / 1.5)  # 0-19

        if sign_idx % 2 == 0:  # Odd signs (Movable)
            return (0 + part) % 12  # Start from Aries
        else:  # Even signs
            return (8 + part) % 12  # Start from Sagittarius

    def calculate_d24(self, longitude):
        """D-24: Chaturvimsamsa/Siddhamsa Chart (Education/Learning) - 24 divisions"""
        sign_idx = self.get_sign_index(longitude)
        degree = self.get_degree_in_sign(longitude)

        part = int(degree / 1.25)  # 0-23 (30/24)

        if sign_idx % 2 == 0:  # Odd signs
            return (4 + part) % 12  # Start from Leo
        else:  # Even signs
            return (3 + part) % 12  # Start from Cancer

    def calculate_d27(self, longitude):
        """D-27: Bhamsa Chart (Strength/Weakness) - 27 divisions"""
        sign_idx = self.get_sign_index(longitude)
        degree = self.get_degree_in_sign(longitude)

        part = int(degree / (30/27))  # 27 parts per sign

        # All signs count from same position
        return (sign_idx + int(part * 12 / 27)) % 12

    def calculate_d30(self, longitude):
        """D-30: Trimsamsa Chart (Evils/Misfortunes) - 30 divisions"""
        sign_idx = self.get_sign_index(longitude)
        degree = self.get_degree_in_sign(longitude)

        # Complex ruleset for Trimsamsa
        if sign_idx % 2 == 0:  # Odd signs
            if degree < 5:
                return 0  # Mars - Aries
            elif degree < 10:
                return 5  # Saturn - Virgo
            elif degree < 18:
                return 3  # Jupiter - Cancer
            elif degree < 25:
                return 2  # Mercury - Gemini
            else:
                return 4  # Venus - Leo
        else:  # Even signs
            if degree < 5:
                return 5  # Venus - Virgo
            elif degree < 12:
                return 4  # Mercury - Leo
            elif degree < 20:
                return 3  # Jupiter - Cancer
            elif degree < 25:
                return 1  # Mars - Taurus
            else:
                return 6  # Saturn - Libra

    def calculate_d40(self, longitude):
        """D-40: Khavedamsa Chart (Auspicious/Inauspicious Effects) - 40 divisions"""
        sign_idx = self.get_sign_index(longitude)
        degree = self.get_degree_in_sign(longitude)

        part = int(degree / 0.75)  # 40 parts (30/40 = 0.75)

        if sign_idx % 2 == 0:  # Odd signs
            return (0 + part) % 12  # Start from Aries
        else:  # Even signs
            return (6 + part) % 12  # Start from Libra

    def calculate_d45(self, longitude):
        """D-45: Akshavedamsa Chart (General Welfare) - 45 divisions"""
        sign_idx = self.get_sign_index(longitude)
        degree = self.get_degree_in_sign(longitude)

        part = int(degree / (30/45))  # 45 parts

        # All signs count from the sign itself
        return (sign_idx + int(part * 12 / 45)) % 12

    def calculate_d60(self, longitude):
        """D-60: Shashtiamsa Chart (Karma/Past Life) - 60 divisions"""
        sign_idx = self.get_sign_index(longitude)
        degree = self.get_degree_in_sign(longitude)

        part = int(degree / 0.5)  # 60 parts (30/60 = 0.5)
        return (sign_idx + int(part / 5)) % 12

    def get_all_divisional_positions(self, longitude):
        """
        Calculate all divisional chart positions for a given longitude.
        Returns a dictionary with chart names as keys.
        """
        calculator = DivisionalChartCalculator()

        return {
            "D1": {"sign_index": calculator.calculate_d1(longitude), "sign": self.SIGNS[calculator.calculate_d1(longitude)]},
            "D2": {"sign_index": calculator.calculate_d2(longitude), "sign": self.SIGNS[calculator.calculate_d2(longitude)]},
            "D3": {"sign_index": calculator.calculate_d3(longitude), "sign": self.SIGNS[calculator.calculate_d3(longitude)]},
            "D4": {"sign_index": calculator.calculate_d4(longitude), "sign": self.SIGNS[calculator.calculate_d4(longitude)]},
            "D7": {"sign_index": calculator.calculate_d7(longitude), "sign": self.SIGNS[calculator.calculate_d7(longitude)]},
            "D9": {"sign_index": calculator.calculate_d9(longitude), "sign": self.SIGNS[calculator.calculate_d9(longitude)]},
            "D10": {"sign_index": calculator.calculate_d10(longitude), "sign": self.SIGNS[calculator.calculate_d10(longitude)]},
            "D12": {"sign_index": calculator.calculate_d12(longitude), "sign": self.SIGNS[calculator.calculate_d12(longitude)]},
            "D16": {"sign_index": calculator.calculate_d16(longitude), "sign": self.SIGNS[calculator.calculate_d16(longitude)]},
            "D20": {"sign_index": calculator.calculate_d20(longitude), "sign": self.SIGNS[calculator.calculate_d20(longitude)]},
            "D24": {"sign_index": calculator.calculate_d24(longitude), "sign": self.SIGNS[calculator.calculate_d24(longitude)]},
            "D27": {"sign_index": calculator.calculate_d27(longitude), "sign": self.SIGNS[calculator.calculate_d27(longitude)]},
            "D30": {"sign_index": calculator.calculate_d30(longitude), "sign": self.SIGNS[calculator.calculate_d30(longitude)]},
            "D40": {"sign_index": calculator.calculate_d40(longitude), "sign": self.SIGNS[calculator.calculate_d40(longitude)]},
            "D45": {"sign_index": calculator.calculate_d45(longitude), "sign": self.SIGNS[calculator.calculate_d45(longitude)]},
            "D60": {"sign_index": calculator.calculate_d60(longitude), "sign": self.SIGNS[calculator.calculate_d60(longitude)]},
        }


def get_divisional_chart_info():
    """
    Returns metadata about all divisional charts
    """
    return {
        "D1": {"name": "Rasi", "purpose": "Physical body & overall life", "divisions": 1},
        "D2": {"name": "Hora", "purpose": "Wealth & financial matters", "divisions": 2},
        "D3": {"name": "Drekkana", "purpose": "Siblings & courage", "divisions": 3},
        "D4": {"name": "Chaturthamsa", "purpose": "Property & fortune", "divisions": 4},
        "D7": {"name": "Saptamsa", "purpose": "Children & progeny", "divisions": 7},
        "D9": {"name": "Navamsa", "purpose": "Marriage & dharma", "divisions": 9},
        "D10": {"name": "Dasamsa", "purpose": "Career & profession", "divisions": 10},
        "D12": {"name": "Dwadasamsa", "purpose": "Parents & ancestors", "divisions": 12},
        "D16": {"name": "Shodasamsa", "purpose": "Vehicles & comforts", "divisions": 16},
        "D20": {"name": "Vimsamsa", "purpose": "Spiritual pursuits", "divisions": 20},
        "D24": {"name": "Chaturvimsamsa", "purpose": "Education & learning", "divisions": 24},
        "D27": {"name": "Bhamsa", "purpose": "Strength & weakness", "divisions": 27},
        "D30": {"name": "Trimsamsa", "purpose": "Evils & misfortunes", "divisions": 30},
        "D40": {"name": "Khavedamsa", "purpose": "Auspicious effects", "divisions": 40},
        "D45": {"name": "Akshavedamsa", "purpose": "General welfare", "divisions": 45},
        "D60": {"name": "Shashtiamsa", "purpose": "Karma & past life", "divisions": 60},
    }
