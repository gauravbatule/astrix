import os
import logging
import re
from typing import Any, Dict, List, Set, Tuple

import pandas as pd

logger = logging.getLogger("astro.knowledge")

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

TOPIC_KEYWORDS = {
    "marriage": ["marriage", "spouse", "wedding", "partner", "husband", "wife", "relationship"],
    "love": ["love", "romance", "dating", "attraction", "compatibility"],
    "career": ["career", "job", "profession", "promotion", "business", "work"],
    "money": ["money", "finance", "wealth", "income", "earning", "loan", "debt"],
    "health": ["health", "disease", "illness", "recovery", "stress", "medical"],
    "education": ["education", "study", "exam", "learning", "degree"],
    "children": ["child", "children", "pregnancy", "progeny"],
    "spirituality": ["spiritual", "moksha", "meditation", "sadhana", "karma"],
}

TOPIC_PLANETS = {
    "marriage": ["Venus", "Jupiter", "Moon"],
    "love": ["Venus", "Moon", "Mars"],
    "career": ["Sun", "Saturn", "Mercury", "Jupiter"],
    "money": ["Jupiter", "Venus", "Mercury", "Saturn"],
    "health": ["Sun", "Moon", "Mars", "Saturn"],
    "education": ["Mercury", "Jupiter", "Moon"],
    "children": ["Jupiter", "Moon", "Sun"],
    "spirituality": ["Jupiter", "Ketu", "Saturn"],
    "general": ["Sun", "Moon", "Jupiter"],
}

SERVICE_DATASETS = {
    "vedic": ["vedic"],
    "kp": ["kp"],
    "lal_kitab": ["lal_kitab"],
    "nadi": ["nadi"],
    "numerology": ["numerology"],
    "tarot": ["tarot"],
    "aura": ["aura"],
    "dreams": ["dreams"],
    "palmistry": ["palmistry"],
    "mole": ["mole"],
    "face": ["face"],
}

BOOK_TRADITIONS_BY_MODE = {
    "vedic": {"vedic", "jaimini", "nadi", "classical"},
    "kp": {"kp", "classical"},
    "lal_kitab": {"lal kitab", "classical"},
    "nadi": {"nadi", "classical"},
}


class KnowledgeBase:
    def __init__(self) -> None:
        self.data: Dict[str, pd.DataFrame] = {}
        self.loaded = False

    def load_data(self) -> None:
        """Load all available CSV data files into memory."""
        if self.loaded:
            return

        sources = {
            "vedic": "vedic_parashara.csv",
            "kp": "kp_significators.csv",
            "lal_kitab": "lal_kitab_remedies.csv",
            "nadi": "nadi_conjunctions.csv",
            "gemstones": "gemstones.csv",
            "rudraksha": "rudraksha.csv",
            "numerology": "numerology_phillips.csv",
            "tarot": "tarot_rider_waite.csv",
            "aura": "aura_colors.csv",
            "dreams": "dream_meanings.csv",
            "palmistry": "palmistry_benham.csv",
            "mole": "mole_reading.csv",
            "face": "face_reading_xi_yuan.csv",
            "books": "astrology_books.csv",
        }

        for key, filename in sources.items():
            path = os.path.join(DATA_DIR, filename)
            if not os.path.exists(path):
                logger.warning("File not found: %s", filename)
                continue
            try:
                # Skip malformed rows so one noisy CSV does not break the whole KB.
                df = pd.read_csv(path, on_bad_lines="skip")
                df.columns = [str(c).strip() for c in df.columns]
                self.data[key] = df.fillna("")
            except Exception as err:
                logger.warning("Failed to load %s: %s", filename, err)

        self.loaded = True
        logger.info("Knowledge base loaded with %d datasets.", len(self.data))

    @staticmethod
    def _norm(value: Any) -> str:
        return str(value).strip().lower()

    @staticmethod
    def _slug_sign(sign: str) -> str:
        return sign.strip().lower().replace(" ", "_")

    @staticmethod
    def _safe_planet_block(chart_data: Dict[str, Any], planet: str) -> Dict[str, Any]:
        return chart_data.get("planets", {}).get(planet, {}) if chart_data else {}

    @staticmethod
    def _word_in_text(word: str, text: str) -> bool:
        pattern = r"\b" + re.escape(word.lower()) + r"\b"
        return bool(re.search(pattern, text.lower()))

    def _extract_topics(self, query: str) -> List[str]:
        text = (query or "").lower()
        topics: Set[str] = set()
        for topic, keywords in TOPIC_KEYWORDS.items():
            if any(self._word_in_text(k, text) for k in keywords):
                topics.add(topic)
        if not topics:
            topics.add("general")
        return sorted(topics)

    def _topic_planets(self, topics: List[str]) -> List[str]:
        seen: Set[str] = set()
        ordered: List[str] = []
        for topic in topics:
            for planet in TOPIC_PLANETS.get(topic, []):
                if planet not in seen:
                    seen.add(planet)
                    ordered.append(planet)
        if not ordered:
            return TOPIC_PLANETS["general"]
        return ordered

    def _calculate_whole_sign_house(self, chart_data: Dict[str, Any], planet: str) -> int | None:
        try:
            asc_lon = float(chart_data.get("ascendant", {}).get("longitude"))
            planet_lon = float(self._safe_planet_block(chart_data, planet).get("longitude"))
            asc_sign_idx = int(asc_lon // 30) % 12
            planet_sign_idx = int(planet_lon // 30) % 12
            return ((planet_sign_idx - asc_sign_idx) % 12) + 1
        except Exception:
            return None

    def _collect_vedic_context(
        self, topics: List[str], chart_data: Dict[str, Any]
    ) -> Tuple[List[str], List[Dict[str, str]]]:
        df = self.data.get("vedic")
        if df is None or df.empty or "key_id" not in df.columns:
            return [], []

        lines: List[str] = []
        sources: List[Dict[str, str]] = []
        planets = self._topic_planets(topics)

        for planet in planets:
            sign = self._safe_planet_block(chart_data, planet).get("zodiac_sign")
            if not sign:
                continue

            key_id = f"{planet.lower()}_{self._slug_sign(sign)}"
            matches = df[df["key_id"].astype(str).str.lower() == key_id]
            if matches.empty:
                continue

            row = matches.iloc[0]
            pred = str(row.get("prediction_hinglish", "")).strip()
            ref = str(row.get("shloka_ref", "")).strip()
            if not pred:
                continue

            text = f"{planet} in {sign}: {pred}"
            if ref:
                text += f" (Ref: {ref})"
            lines.append(text)
            sources.append(
                {
                    "type": "rule",
                    "source": "Vedic",
                    "planet": planet,
                    "reference": ref or "Parashara table row",
                }
            )

            if len(lines) >= 4:
                break

        return lines, sources

    def _collect_kp_context(
        self, topics: List[str], chart_data: Dict[str, Any]
    ) -> Tuple[List[str], List[Dict[str, str]]]:
        df = self.data.get("kp")
        needed = {"planet", "star_lord_level_1", "prediction_hinglish"}
        if df is None or df.empty or not needed.issubset(set(df.columns)):
            return [], []

        lines: List[str] = []
        sources: List[Dict[str, str]] = []

        for planet in self._topic_planets(topics):
            nak = str(self._safe_planet_block(chart_data, planet).get("nakshatra", "")).strip()
            if not nak:
                continue

            matches = df[
                (df["planet"].astype(str).str.lower() == planet.lower())
                & (df["star_lord_level_1"].astype(str).str.lower() == nak.lower())
            ]
            if matches.empty:
                continue

            row = matches.iloc[0]
            pred = str(row.get("prediction_hinglish", "")).strip()
            if not pred:
                continue

            lines.append(f"{planet} in {nak}: {pred}")
            sources.append(
                {
                    "type": "rule",
                    "source": "KP",
                    "planet": planet,
                    "reference": f"{planet}/{nak} significator row",
                }
            )
            if len(lines) >= 4:
                break

        return lines, sources

    def _collect_lal_kitab_context(
        self, topics: List[str], chart_data: Dict[str, Any]
    ) -> Tuple[List[str], List[Dict[str, str]]]:
        df = self.data.get("lal_kitab")
        needed = {"planet", "house", "remedy_hinglish"}
        if df is None or df.empty or not needed.issubset(set(df.columns)):
            return [], []

        lines: List[str] = []
        sources: List[Dict[str, str]] = []
        house_col = pd.to_numeric(df["house"], errors="coerce")

        for planet in self._topic_planets(topics):
            house_num = self._calculate_whole_sign_house(chart_data, planet)
            if house_num is None:
                continue
            matches = df[
                (df["planet"].astype(str).str.lower() == planet.lower())
                & (house_col == house_num)
            ]
            if matches.empty:
                continue

            row = matches.iloc[0]
            remedy = str(row.get("remedy_hinglish", "")).strip()
            if not remedy:
                continue

            lines.append(f"{planet} in House {house_num}: {remedy}")
            sources.append(
                {
                    "type": "remedy",
                    "source": "Lal Kitab",
                    "planet": planet,
                    "reference": f"{planet}/House {house_num} remedy row",
                }
            )
            if len(lines) >= 4:
                break

        return lines, sources

    def _collect_generic_mode_context(
        self, service_mode: str
    ) -> Tuple[List[str], List[Dict[str, str]]]:
        datasets = SERVICE_DATASETS.get(service_mode, [])
        for key in datasets:
            df = self.data.get(key)
            if df is None or df.empty:
                continue
            row = df.iloc[0].to_dict()
            values = [str(v).strip() for v in row.values() if str(v).strip()]
            if not values:
                continue
            preview = " | ".join(values[:3])
            return [f"{service_mode.upper()} reference: {preview}"], [
                {"type": "dataset", "source": service_mode.upper(), "reference": f"{key}.csv row"}
            ]
        return [], []

    def _collect_books_context(
        self, topics: List[str], service_mode: str
    ) -> Tuple[List[str], List[Dict[str, str]]]:
        df = self.data.get("books")
        required = {"tradition", "title", "prediction_domains"}
        if df is None or df.empty or not required.issubset(set(df.columns)):
            return [], []

        topic_set = set(topics)
        allowed_traditions = BOOK_TRADITIONS_BY_MODE.get(service_mode, set())
        ranked: List[Tuple[int, Dict[str, str]]] = []
        author_col = "author_or_attribution" if "author_or_attribution" in df.columns else "author"
        contribution_col = "key_contribution" if "key_contribution" in df.columns else "ai_usage_notes"

        for _, row in df.iterrows():
            tradition = self._norm(row.get("tradition", ""))
            title = str(row.get("title", "")).strip()
            author = str(row.get(author_col, "")).strip()
            domains = {
                self._norm(x)
                for x in re.split(r"[|;]", str(row.get("prediction_domains", "")))
                if self._norm(x)
            }
            contribution = str(row.get(contribution_col, "")).strip()

            if not title:
                continue

            score = len(topic_set.intersection(domains))
            if "general" in topic_set:
                score += 1
            if allowed_traditions and tradition in allowed_traditions:
                score += 2

            ranked.append(
                (
                    score,
                    {
                        "tradition": tradition or "classical",
                        "title": title,
                        "author": author or "Traditional attribution",
                        "contribution": contribution or "Classical predictive principles",
                    },
                )
            )

        ranked.sort(key=lambda item: item[0], reverse=True)
        top_books = [entry for score, entry in ranked if score > 0][:4]
        if not top_books:
            top_books = [entry for _, entry in ranked[:3]]

        lines: List[str] = []
        sources: List[Dict[str, str]] = []
        for book in top_books:
            lines.append(
                f"{book['title']} ({book['author']}): {book['contribution']}"
            )
            sources.append(
                {
                    "type": "book",
                    "source": book["tradition"].upper(),
                    "reference": book["title"],
                }
            )

        return lines, sources

    @staticmethod
    def _normalize_service_mode(service_mode: str) -> str:
        mode = (service_mode or "vedic").strip().lower()
        if mode in SERVICE_DATASETS:
            return mode
        return "vedic"

    def get_relevant_context_bundle(
        self, query: str, chart_data: Dict[str, Any], service_mode: str = "vedic"
    ) -> Dict[str, Any]:
        """Return context text, detected topics, and source metadata."""
        if not self.loaded:
            self.load_data()

        mode = self._normalize_service_mode(service_mode)
        topics = self._extract_topics(query or "")
        context_blocks: List[str] = []
        sources: List[Dict[str, str]] = []

        mode_lines: List[str] = []
        mode_sources: List[Dict[str, str]] = []

        if mode == "vedic":
            mode_lines, mode_sources = self._collect_vedic_context(topics, chart_data or {})
        elif mode == "kp":
            mode_lines, mode_sources = self._collect_kp_context(topics, chart_data or {})
        elif mode == "lal_kitab":
            mode_lines, mode_sources = self._collect_lal_kitab_context(topics, chart_data or {})
        else:
            mode_lines, mode_sources = self._collect_generic_mode_context(mode)

        if mode_lines:
            context_blocks.append(f"{mode.upper()}_RULES:\n- " + "\n- ".join(mode_lines))
            sources.extend(mode_sources)

        book_lines, book_sources = self._collect_books_context(topics, mode)
        if book_lines:
            context_blocks.append("BOOK_REFERENCES:\n- " + "\n- ".join(book_lines))
            sources.extend(book_sources)

        if not context_blocks:
            context_blocks.append("General astrological principles apply. Use chart-specific details carefully.")

        context_blocks.append(
            "QUALITY_NOTE: Birth time precision matters. A small time shift can change houses and prediction depth."
        )

        return {
            "context": "\n\n".join(context_blocks),
            "topics": topics,
            "sources": sources[:10],
            "service_mode": mode,
        }

    def get_relevant_context(self, query: str, chart_data: Dict[str, Any], service_mode: str = "vedic") -> str:
        """Backward-compatible text-only context API used by older call sites."""
        bundle = self.get_relevant_context_bundle(query, chart_data, service_mode)
        return bundle["context"]


kb = KnowledgeBase()
