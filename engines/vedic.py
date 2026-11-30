import logging
import numpy as np
import os

# Temporary compatibility shim for NumPy builds on Python 3.13 where float_ alias is missing.
if not hasattr(np, "float_"):
    np.float_ = float

from skyfield.api import load, Topos, Star
from skyfield.data import hipparcos
import math
import datetime
from .divisional_charts import DivisionalChartCalculator, get_divisional_chart_info

logger = logging.getLogger("astro.engine.vedic")

# Load Ephemeris (will download if missing)
# Use a local path or fallback to download
try:
    # Check if we have it in the parent 'astrix' folder or current
    possible_paths = ['de421.bsp', 'astrix/de421.bsp', '../de421.bsp']
    loaded = False
    for p in possible_paths:
        if os.path.exists(p):
            eph = load(p)
            loaded = True
            break
    if not loaded:
        logger.warning("Ephemeris file not found locally. Downloading de421.bsp...")
        eph = load('de421.bsp')
except Exception as e:
    logger.warning(f"Failed to load ephemeris, will attempt download: {e}")
    eph = load('de421.bsp')

earth = eph['earth']
ts = load.timescale()

# Planets mapping
PLANET_MAP = {
    'Sun': 'sun',
    'Moon': 'moon',
    'Mercury': 'mercury',
    'Venus': 'venus',
    'Mars': 'mars',
    'Jupiter': 'jupiter barycenter',
    'Saturn': 'saturn barycenter',
    'Uranus': 'uranus barycenter',
    'Neptune': 'neptune barycenter',
    'Pluto': 'pluto barycenter'
}

def get_ayanamsa(jd):
    """
    Calculate Lahiri Ayanamsa for a given Julian Date.
    """
    # J2000 epoch
    t = (jd - 2451545.0) / 36525.0
    # Lahiri Ayanamsa at J2000 is approx 23.85 degrees
    base = 23.857
    rate = 1.396 # Degrees per century
    ayanamsa = base + rate * t
    return ayanamsa

def normalize_angle(angle):
    return angle % 360

def get_zodiac_sign(lon):
    signs = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
             "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
    return signs[int(lon / 30)]

def calculate_navamsa(lon_deg):
    navamsa_arc = 3 + (20/60.0) # 3.3333...
    abs_nav_index = int(lon_deg / navamsa_arc)
    return abs_nav_index % 12

def get_nakshatra(lon):
    nakshatras = [
        "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha",
        "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
        "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
    ]
    nak_arc = 13.333333333
    idx = int(lon / nak_arc)
    return idx + 1, nakshatras[idx % 27]

def calculate_vimshottari_dasha(moon_lon, birth_date):
    """
    Calculates Vimshottari Dasha sequence.
    """
    DASA_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
    DASA_YEARS = {
        "Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7,
        "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17
    }

    # Nakshatra info
    nak_arc = 13.333333333
    normalized_lon = normalize_angle(moon_lon)
    nak_idx = int(normalized_lon / nak_arc) # 0-26

    # Fraction traversed in nakshatra
    nak_start = nak_idx * nak_arc
    traversed = normalized_lon - nak_start
    fraction = traversed / nak_arc
    remaining_fraction = 1.0 - fraction

    # Lord of the nakshatra
    # Sequence of lords repeats every 9 nakshatras starting from Ashwini (Ketu)
    lord_idx = nak_idx % 9
    current_lord = DASA_ORDER[lord_idx]
    total_years = DASA_YEARS[current_lord]

    balance_years = remaining_fraction * total_years

    # Determine current date dasha
    try:
        birth_dt = datetime.datetime.strptime(birth_date, "%Y-%m-%d")
    except:
        birth_dt = datetime.datetime.now() # Fallback

    current_date = datetime.datetime.now()
    age_days = (current_date - birth_dt).days
    age_years = age_days / 365.25

    # Find which dasha is active now
    # 1. First dasha (Birth)
    balance_remaining = balance_years
    current_dasha_lord = current_lord

    if age_years < balance_remaining:
        current_dasha_lord = current_lord
    else:
        # Move to next dashas
        time_passed = balance_remaining
        curr_idx = (DASA_ORDER.index(current_lord) + 1) % 9

        # Limit loop to avoid infinite loops if something is wrong
        for _ in range(20):
            lord = DASA_ORDER[curr_idx]
            duration = DASA_YEARS[lord]
            if age_years < (time_passed + duration):
                current_dasha_lord = lord
                break
            time_passed += duration
            curr_idx = (curr_idx + 1) % 9

            # Vimshottari cycle is 120 years. If age > 120, we wrap around conceptually but
            # for this simple calc we might just stop or loop.
            # Realistically, just taking modulo 120 of age after balance would be better but
            # this loop is sufficient for most lifespans.

    return {
        "birth_lord": current_lord,
        "balance_years": balance_years,
        "current_dasha_lord": current_dasha_lord
    }

def get_tithi(moon_lon, sun_lon):
    diff = normalize_angle(moon_lon - sun_lon)
    tithi_num = int(diff / 12) + 1
    paksha = "Shukla" if tithi_num <= 15 else "Krishna"
    display_num = tithi_num if tithi_num <= 15 else tithi_num - 15
    return f"{paksha} {display_num}"

def get_yoga(moon_lon, sun_lon):
    total = normalize_angle(moon_lon + sun_lon)
    yoga_arc = 13.333333333
    idx = int(total / yoga_arc)
    yogas = [
        "Vishkumbha", "Priti", "Ayushman", "Saubhagya", "Sobhana", "Atiganda", "Sukarma", "Dhriti", "Shula",
        "Ganda", "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyan",
        "Parigha", "Shiva", "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti"
    ]
    return yogas[idx % 27]

def calculate_chart(birth_date, birth_time, lat, lon, timezone_offset_min=0):
    """
    Calculates the Vedic chart (D-1), Navamsa (D-9), and Panchang using Skyfield.
    Returns dictionary with all chart data.
    """
    try:
        # Parse Date/Time
        y, m, d = map(int, birth_date.split('-'))
        # Handle time formats
        time_parts = birth_time.split(':')
        if len(time_parts) == 2:
            h, min_ = map(int, time_parts)
            s = 0
        elif len(time_parts) == 3:
            h, min_, s = map(int, time_parts)
        else:
            h, min_, s = 0, 0, 0

        # Create Time Object (UTC)
        # Note: Input time is assumed to be local time. timezone_offset_min is subtracted to get UTC.
        # However, typically users might provide UTC directly or we handle it in frontend.
        # For now, following the original logic.
        dt_local = datetime.datetime(y, m, d, h, min_, s)
        dt_utc = dt_local - datetime.timedelta(minutes=timezone_offset_min)

        t = ts.utc(dt_utc.year, dt_utc.month, dt_utc.day, dt_utc.hour, dt_utc.minute, dt_utc.second)
        jd = t.ut1

        # Observer
        observer = earth + Topos(latitude_degrees=lat, longitude_degrees=lon)

        # Ayanamsa
        ayanamsa = get_ayanamsa(jd)

        # Calculate Planets
        planets_data = {}
        signs = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
                 "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]

        div_calc = DivisionalChartCalculator()

        for name, kernel_name in PLANET_MAP.items():
            body = eph[kernel_name]
            astrometric = observer.at(t).observe(body)
            apparent = astrometric.apparent()
            _, lon_ecl, _ = apparent.ecliptic_latlon()

            # Tropical Longitude
            trop_lon = lon_ecl.degrees

            # Sidereal Longitude
            sid_lon = normalize_angle(trop_lon - ayanamsa)

            # D-9 Calculation
            d9_sign_idx = calculate_navamsa(sid_lon)

            # Nakshatra Calculation
            nak_idx, nak_name = get_nakshatra(sid_lon)

            # Calculate ALL divisional chart positions
            all_divisions = div_calc.get_all_divisional_positions(sid_lon)

            planets_data[name] = {
                "longitude": sid_lon,
                "zodiac_sign": get_zodiac_sign(sid_lon),
                "degree_in_sign": sid_lon % 30,
                "navamsa_sign": signs[d9_sign_idx],
                "nakshatra": nak_name,
                "nakshatra_idx": nak_idx,
                "is_retrograde": False, # Simple placeholder
                "divisional_positions": all_divisions
            }

        # Calculate Ascendant (Lagna)
        T_cent = (jd - 2451545.0) / 36525.0
        gmst = 280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * T_cent**2 - (T_cent**3) / 38710000
        gmst = normalize_angle(gmst)
        lst = normalize_angle(gmst + lon)

        epsilon_deg = 23.4393 - 0.01300 * T_cent
        epsilon_rad = math.radians(epsilon_deg)
        lat_rad = math.radians(lat)
        lst_rad = math.radians(lst)

        raw_asc_rad = math.atan2(
            math.sin(lst_rad),
            math.cos(lst_rad) * math.cos(epsilon_rad) - math.tan(lat_rad) * math.sin(epsilon_rad)
        )
        raw_asc = normalize_angle(math.degrees(raw_asc_rad))

        # Apply Ayanamsa to Ascendant
        sid_asc = normalize_angle(raw_asc - ayanamsa)
        d9_asc_idx = calculate_navamsa(sid_asc)

        asc_divisions = div_calc.get_all_divisional_positions(sid_asc)

        asc_data = {
            "longitude": sid_asc,
            "zodiac_sign": get_zodiac_sign(sid_asc),
            "degree_in_sign": sid_asc % 30,
            "navamsa_sign": signs[d9_asc_idx],
            "divisional_positions": asc_divisions
        }

        # Houses
        houses = []
        for i in range(12):
            cusp_lon = normalize_angle(sid_asc + i * 30)
            houses.append({
                "cusp_number": i + 1,
                "longitude": cusp_lon,
                "zodiac_sign": get_zodiac_sign(cusp_lon)
            })

        # Rahu/Ketu
        rahu_mean = normalize_angle(125.04452 - 1934.136261 * T_cent)
        rahu_sid = normalize_angle(rahu_mean - ayanamsa)
        ketu_sid = normalize_angle(rahu_sid + 180)

        rahu_divisions = div_calc.get_all_divisional_positions(rahu_sid)
        ketu_divisions = div_calc.get_all_divisional_positions(ketu_sid)

        planets_data['Rahu'] = {
            "longitude": rahu_sid,
            "zodiac_sign": get_zodiac_sign(rahu_sid),
            "degree_in_sign": rahu_sid % 30,
            "navamsa_sign": signs[calculate_navamsa(rahu_sid)],
            "divisional_positions": rahu_divisions,
             "nakshatra": get_nakshatra(rahu_sid)[1]
        }
        planets_data['Ketu'] = {
            "longitude": ketu_sid,
            "zodiac_sign": get_zodiac_sign(ketu_sid),
            "degree_in_sign": ketu_sid % 30,
            "navamsa_sign": signs[calculate_navamsa(ketu_sid)],
            "divisional_positions": ketu_divisions,
            "nakshatra": get_nakshatra(ketu_sid)[1]
        }

        # Calculate Panchang
        sun_lon = planets_data['Sun']['longitude']
        moon_lon = planets_data['Moon']['longitude']

        panchang = {
            "tithi": get_tithi(moon_lon, sun_lon),
            "yoga": get_yoga(moon_lon, sun_lon),
            "nakshatra": planets_data['Moon']['nakshatra']
        }

        # Calculate Vimshottari Dasha
        dasha = calculate_vimshottari_dasha(moon_lon, birth_date)

        return {
            "ascendant": asc_data,
            "planets": planets_data,
            "houses": houses,
            "panchang": panchang,
            "dasha": dasha,
            "ayanamsa": ayanamsa,
            "jd": jd,
            "divisional_chart_info": get_divisional_chart_info()
        }

    except Exception as e:
        logger.error(f"Calculation Error: {e}")
        raise

def calculate_transits(natal_chart):
    """
    Calculate current transits relative to the natal chart.
    Returns a list of significant transit aspects.
    """
    try:
        now = datetime.datetime.utcnow()
        # Use a default location for transits (e.g., Ujjain or 0,0) as geocentric mostly matters
        # but let's use 0,0 for simplicity
        t = ts.utc(now.year, now.month, now.day, now.hour, now.minute, now.second)
        jd = t.ut1
        observer = earth + Topos(latitude_degrees=0, longitude_degrees=0)
        ayanamsa = get_ayanamsa(jd)

        transit_data = {}

        # Calculate current positions
        for name, kernel_name in PLANET_MAP.items():
            if name in ['Ascendant', 'Ketu']: continue # Skip points for now

            body = eph[kernel_name]
            astrometric = observer.at(t).observe(body)
            apparent = astrometric.apparent()
            _, lon_ecl, _ = apparent.ecliptic_latlon()
            trop_lon = lon_ecl.degrees
            sid_lon = normalize_angle(trop_lon - ayanamsa)

            transit_data[name] = {
                "longitude": sid_lon,
                "sign": get_zodiac_sign(sid_lon)
            }

        # Compare with natal
        transit_report = []
        natal_planets = natal_chart.get("planets", {})
        natal_moon_sign = natal_planets.get("Moon", {}).get("zodiac_sign")

        # Moon Sign Transits (Gochara)
        if natal_moon_sign:
            signs = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
                     "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
            moon_idx = signs.index(natal_moon_sign)

            for planet, data in transit_data.items():
                transit_sign = data["sign"]
                transit_idx = signs.index(transit_sign)
                house_from_moon = ((transit_idx - moon_idx) % 12) + 1

                transit_report.append({
                    "planet": planet,
                    "transit_sign": transit_sign,
                    "house_from_moon": house_from_moon
                })

        return transit_report

    except Exception as e:
        logger.error(f"Transit Calculation Error: {e}")
        return []

