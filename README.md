# Astrix — Divine Vedic Astrology AI 🔮

Astrix is a sophisticated, AI-powered **Vedic and KP Astrology** application with a stunning "Divine Interface" aesthetic. It delivers personalized astrological readings, interactive birth chart visualization, voice consultations, and Dasha predictions — all powered by large language models and classical Vedic calculation algorithms running entirely in the browser.

---

## Table of Contents

1. [Features](#-features)
2. [Design Philosophy](#-design-philosophy)
3. [Tech Stack](#️-tech-stack)
4. [Project Structure](#-project-structure)
5. [Prerequisites](#-prerequisites)
6. [Installation & Local Development](#-installation--local-development)
7. [Environment Variables](#-environment-variables)
8. [Usage Guide](#-usage-guide)
9. [API Reference](#-api-reference)
10. [Astrological Engine (astro.js)](#-astrological-engine-astrojs)
11. [Frontend Architecture](#-frontend-architecture)
12. [Configuration](#-configuration)
13. [Deployment](#-deployment)
14. [Testing](#-testing)
15. [Contributing](#-contributing)
16. [License](#-license)
17. [Acknowledgments](#-acknowledgments)
18. [Disclaimer](#️-disclaimer)

---

## ✨ Features

| Feature | Description |
|---|---|
| **Intelligent Astrological AI** | Powered by Groq LLMs with deep knowledge of Vedic & KP astrology |
| **Birth Chart Generation** | Calculate and visualize detailed birth charts with planetary positions, house cusps, and an interactive SVG wheel |
| **KP System Analysis** | Star Lords (Nakshatra Lords), Sub Lords, and Sub-Sub Lords for precise predictions |
| **Vimshottari Dasha** | Full Mahadasha / Antardasha / Pratyantardasha timeline with current period highlighted |
| **Voice Interactions** | Record voice notes (WebM/Opus) → transcribed via Whisper → AI responds with synthesized audio |
| **Bilingual Conversations** | Natural Hinglish (Hindi + English) for text chat; pure English for voice responses |
| **Daily Horoscope** | One-tap personalized daily cosmic insight based on your natal chart |
| **Conversation Memory** | Maintains the last 10 message turns as context throughout your consultation |
| **Session Persistence** | Birth details and chart are saved in `localStorage` and restored on reload |
| **Divine Interface** | Glassmorphism UI with animated Mandala backgrounds, Saffron/Gold color palette, and Cinzel typography |
| **Responsive Design** | Tab-based mobile layout; full split-panel desktop layout |

---

## 🎨 Design Philosophy

The **"Divine Interface"** fuses modern glassmorphism with sacred geometry aesthetics:

- **Color palette** — Saffron (`#FF9933`), Gold (`#FFD700`), Deep Maroon (`#3D0000`), Void Black (`#0A0000`)
- **Animated Mandala** — CSS-animated background that sets a meditative mood
- **Typography** — `Cinzel` (display, spiritual feel) + `Outfit` (body, clean readability)
- **Glass elements** — `backdrop-filter: blur` panels with subtle border glows
- **Micro-animations** — typing indicator, reaction bubbles, chart glow pulse

---

## 🛠️ Tech Stack

### Backend (`app.py`)

| Technology | Purpose |
|---|---|
| Python 3.12+ | Runtime |
| Flask 3.0 | HTTP server, routing, static file serving |
| Groq API — Chat | LLM inference (`openai/gpt-oss-120b` / `llama-3.3-70b-versatile`) |
| Groq API — TTS | Speech synthesis (`playai-tts`, voice `Aaliyah-PlayAI` / `Cillian-PlayAI`) |
| Groq API — STT | Speech transcription (`whisper-large-v3`) |
| `requests` | HTTP client with exponential-backoff retry logic |

### Frontend (`static/`)

| Technology | Purpose |
|---|---|
| HTML5 / CSS3 | Structure and Divine Interface styling |
| JavaScript ES6+ (modules) | Application logic |
| `astro.js` | Pure-JS Vedic/KP calculation engine (no server required) |
| `main.js` | UI state management, API calls, voice recording |
| Lucide Icons | SVG icon set |
| OpenStreetMap Nominatim | Geocoding / location auto-complete |
| Web Audio API | In-browser TTS audio playback |
| MediaRecorder API | Voice recording (WebM/Opus) |

---

## 📂 Project Structure

```
astrix/
├── app.py                    # Flask backend – API routes and Groq integrations
├── static/
│   ├── index.html            # Single-page app shell
│   ├── style.css             # Divine Interface – all visual styling
│   ├── main.js               # Frontend logic, state, event handlers
│   └── astro.js              # Vedic/KP calculation engine (pure JS, no dependencies)
├── tests/
│   └── astro.test.js         # Node.js unit tests for astro.js calculations
├── fixtures/
│   ├── sample_input.json     # Example birth-details payload
│   └── sample_output.json    # Example computed chart output
├── .env.example              # Template for required environment variables
├── requirements.txt          # Python dependencies (Flask, requests)
├── vercel.json               # Vercel serverless deployment configuration
├── DEPLOYMENT.md             # Step-by-step deployment guide
├── package.json              # Node.js test runner configuration
└── README.md                 # This file
```

---

## 📋 Prerequisites

- **Python 3.12** or higher
- **pip** (Python package manager)
- **Groq API key** — [Get one free at console.groq.com](https://console.groq.com)
- **Node.js 18+** (only needed to run the JavaScript unit tests)
- A modern web browser with JavaScript enabled (Chrome, Firefox, Safari, Edge)

---

## 🚀 Installation & Local Development

### 1. Clone the repository

```bash
git clone https://github.com/gauravbatule/astrix.git
cd astrix
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy the example file and fill in your values:

```bash
cp .env.example .env
```

Edit `.env`:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_PRIMARY_MODEL=openai/gpt-oss-120b      # optional
GROQ_FALLBACK_MODEL=llama-3.3-70b-versatile  # optional
```

### 4. Start the development server

```bash
python app.py
```

### 5. Open in browser

```
http://127.0.0.1:5000
```

Flask's debug mode is enabled by default (`app.run(debug=True)`), so the server auto-reloads on code changes.

---

## 🔑 Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | ✅ Yes | — | Your Groq API key |
| `GROQ_PRIMARY_MODEL` | No | `openai/gpt-oss-120b` | Primary LLM for chat |
| `GROQ_FALLBACK_MODEL` | No | `llama-3.3-70b-versatile` | Fallback LLM if primary fails |

TTS/STT models are hardcoded constants in `app.py` and are not configurable via environment variables:

| Constant | Value |
|---|---|
| `GROQ_TTS_MODEL` | `playai-tts` |
| `GROQ_TTS_VOICE` | `Aaliyah-PlayAI` (module-level default constant); `Cillian-PlayAI` (used in `invoke_tts()` call) |
| `GROQ_STT_MODEL` | `whisper-large-v3` |

---

## 📱 Usage Guide

### Creating Your Birth Chart

1. Click the **star icon** (Cosmos) in the sidebar, or click **"Align Stars"** in the dashboard panel.
2. Fill in the birth details form:
   - **Name** — Your full name
   - **Date** — Birth date (`YYYY-MM-DD`)
   - **Time** — Birth time (`HH:mm:ss`); more precise = better predictions
   - **Location** — Start typing a city name; select from the auto-complete dropdown (powered by OpenStreetMap)
3. Click **"Align Stars"** to generate your chart. The app will:
   - Geocode your location to latitude/longitude
   - Resolve your local timezone automatically
   - Calculate all planetary longitudes, house cusps, KP table, and Vimshottari Dasha
   - Render an interactive SVG birth chart wheel
   - Send your chart data to the AI for an instant reading

### Text Chat

- Type your question in the input bar and press **Enter** or the send arrow.
- The AI responds in **Hinglish** (Hindi + English mix) by default.
- Use **quick-action chips** (Career, Love, Dasha, Health) for one-tap queries.
- Conversation history (last 10 turns) is sent with every request so the AI remembers context.

### Voice Chat

1. Click the **microphone icon** to start recording.
2. Speak your question naturally.
3. Click the **stop icon** (red square) to end recording.
4. Your voice is transcribed via Whisper, the AI responds in English, and the audio is played back automatically.

### Daily Horoscope

- Once your chart is created, click **"Daily Insight"** in the birth card within the dashboard.
- The AI generates a horoscope based on your natal positions and current date.

### Session Persistence

- Your birth profile is stored in `localStorage`; refreshing the page restores your chart without re-entering details.
- Click the **edit (pencil) icon** in the dashboard header to update your birth details at any time.

---

## 🌐 API Reference

All endpoints are provided by the Flask backend (`app.py`). The frontend communicates exclusively with these routes.

### `GET /`

Serves the main `index.html` single-page application.

---

### `POST /api/chat`

Send a message to the AI astrologer and receive a structured response.

**Request body (JSON):**

```json
{
  "message": "What does my career look like?",
  "context": {},
  "local_birth": {
    "name": "Aanya Sharma",
    "birth_date": "1995-08-15",
    "birth_time": "10:30:00",
    "lat": 19.076,
    "lon": 72.8777
  },
  "chart_data": { ... },
  "is_voice": false,
  "history": [
    { "role": "user", "content": "Hello" },
    { "role": "assistant", "content": "Namaste! ..." }
  ]
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `message` | string | ✅ | User's question or statement |
| `context` | object | No | Arbitrary key-value context hints |
| `local_birth` | object | No | Raw birth details (used if no `chart_data`) |
| `chart_data` | object | No | Full computed chart (planets, houses, KP table, Dasha) |
| `is_voice` | boolean | No | `true` = response includes TTS audio |
| `history` | array | No | Last N `{role, content}` pairs for memory |

**Response (JSON):**

```json
{
  "meta": {
    "model": "openai/gpt-oss-120b",
    "fallback_used": false,
    "audio_warning": "tts_unavailable"
  },
  "messages": ["Your Sun is in Leo...", "This means leadership..."],
  "reaction": "🔥",
  "command": "SHOW_CHART",
  "audio": {
    "audio_base64": "<base64-encoded WAV>",
    "format": "wav",
    "voice": "Cillian-PlayAI"
  }
}
```

| Field | Description |
|---|---|
| `messages` | Array of response paragraphs (rendered sequentially with delays) |
| `reaction` | Optional emoji reaction displayed on the user's message bubble |
| `command` | `"SHOW_CHART"` triggers the chart panel to highlight; omitted otherwise |
| `audio` | Present only when `is_voice: true` and TTS succeeds |
| `meta.audio_warning` | Set to `"tts_unavailable"` or `"tts_error"` when TTS fails |

**Error responses:**

| HTTP Status | Cause |
|---|---|
| `400` | Missing `message` field or malformed JSON |
| `500` | `GROQ_API_KEY` not configured or internal error |
| `503` | Upstream Groq service unavailable |

---

### `POST /api/stt`

Transcribe a voice recording to text using Whisper.

**Request:** `multipart/form-data` with a field named `file` containing the audio blob (WebM/Opus or any format supported by Whisper).

**Response (JSON):**

```json
{
  "transcript": "What is my current Dasha?",
  "confidence": 0.98,
  "raw": { ... }
}
```

---

### `POST /api/tts`

Synthesize text to speech.

**Request body (JSON):**

```json
{ "text": "Your Moon is in Taurus, which gives you stability." }
```

**Response (JSON):**

```json
{
  "audio_base64": "<base64-encoded WAV>",
  "format": "wav",
  "voice": "Cillian-PlayAI"
}
```

---

## 🔭 Astrological Engine (`astro.js`)

All calculations are performed **client-side** in `static/astro.js` using Swiss Ephemeris–style mean longitude formulas. No server round-trip is needed for chart generation.

### Exported Functions

| Function | Signature | Description |
|---|---|---|
| `parseInputs` | `(raw) → normalized` | Validates and normalizes raw form data; throws on invalid date/time format |
| `julianDate` | `({dateString, timeString}, tzOffsetMinutes) → JD` | Converts a local date/time to a Julian Day number |
| `calculatePlanets` | `(jd, precision?) → PlanetMap` | Computes mean longitudes for Sun, Moon, Mercury, Venus, Mars, Jupiter, Saturn, Rahu, Ketu |
| `calculateAscendant` | `(jd, lat, lon, precision?) → AscObject` | Calculates the Ascendant (Lagna) using RAMC and obliquity |
| `calculateHouses` | `(ascLongitude, precision?) → CuspArray` | Derives all 12 Bhava cusps using equal-house division |
| `organizeHouses` | `(planets, cusps) → HouseMap` | Assigns each planet to its Bhava |
| `buildKpTable` | `(planets, cusps, precision?) → KPTable` | Constructs the full KP significator table with Star Lord and Sub Lord for every planet and cusp |
| `calculateVimshottariDasha` | `(moonLongitude, jd, precision?) → DashaObject` | Computes the complete Vimshottari Dasha/Antardasha timeline and identifies the current period |
| `generateSVGWheel` | `(asc, planets, cusps, opts?) → {svg, canvas_instructions}` | Renders a full birth chart wheel as an SVG string |
| `getZodiacSign` | `(longitude) → signIndex` | Returns the zodiac sign index (0 = Aries … 11 = Pisces) for a given ecliptic longitude |
| `getNakshatra` | `(longitude) → {index, name, lord, pada}` | Returns the Nakshatra (lunar mansion) and Pada for a longitude |
| `getSubLord` | `(longitude) → planetName` | Returns the KP Sub Lord planet for a longitude |

### Planetary Bodies Calculated

Sun, Moon, Mercury, Venus, Mars, Jupiter, Saturn, **Rahu** (mean North Node), **Ketu** (South Node = Rahu + 180°)

### Nakshatra System

27 Nakshatras (13°20′ each), with Pada sub-divisions (3°20′ each). Lord sequence follows KP: Ketu → Venus → Sun → Moon → Mars → Rahu → Jupiter → Saturn → Mercury.

### Vimshottari Dasha Periods

| Planet | Years |
|---|---|
| Ketu | 7 |
| Venus | 20 |
| Sun | 6 |
| Moon | 10 |
| Mars | 7 |
| Rahu | 18 |
| Jupiter | 16 |
| Saturn | 19 |
| Mercury | 17 |

---

## 🖥️ Frontend Architecture (`main.js`)

The frontend is a vanilla JavaScript ES-module app (no framework). State is managed in a single plain object:

```js
const state = {
  messages: [],          // full chat history (for rendering)
  recording: false,      // microphone recording in progress
  mediaRecorder: null,   // MediaRecorder instance
  mediaChunks: [],       // recorded audio chunks
  selectedLocation: null,// geocoded location from Nominatim
  locationCandidates: [],// dropdown suggestions
  profile: null,         // persisted birth details (localStorage)
  currentChart: null,    // last computed chart object
  activeTab: 'chat',     // 'chat' | 'dashboard' (mobile only)
};
```

### Key Flows

1. **Birth form submission** → `handleBirthForm()` → calls `astro.js` functions locally → saves profile to `localStorage` → calls AI for instant reading.
2. **Text message** → `handleSend()` → `processUserMessage()` → `POST /api/chat` → renders response messages with per-message delays.
3. **Voice message** → `toggleRecording()` → `MediaRecorder` → `POST /api/stt` → transcript → `processUserMessage(transcript, {}, isVoice=true)` → AI returns audio → auto-play.
4. **Session restore** → `restoreSession()` on page load → re-runs all chart calculations from stored profile → renders welcome-back message.

### Location Auto-complete

Typed city names are debounced (400 ms) and queried against the OpenStreetMap Nominatim API. Results are rendered as a floating dropdown; selecting an item stores the latitude, longitude, and display name in `state.selectedLocation`.

### UI Commands from AI

The AI may include a `"command": "SHOW_CHART"` field in its response. The frontend handles this by:
- **Mobile**: switching to the dashboard tab
- **Desktop**: applying a temporary glow effect to the chart container

---

## 🔧 Configuration

### AI Model Fallback

`invoke_chat_model()` in `app.py` first attempts the primary model. On any HTTP error (including 4xx/5xx) it retries once with the fallback model. Rate-limit responses (`429`) trigger exponential back-off (up to 3 attempts) before falling back.

### Retry Logic

`perform_request_with_retry()` wraps every Groq API call with:
- Up to **3 attempts**
- **Exponential back-off** (`2^attempt` seconds) on `429 Too Many Requests`
- 1-second delay between general retries
- 30-second request timeout

### Precision

Planetary longitudes are rounded to `precision` decimal places (default `4`, range `1–6`). Higher precision improves KP Sub Lord accuracy.

---

## 🚀 Deployment

See [`DEPLOYMENT.md`](DEPLOYMENT.md) for a detailed step-by-step guide. Quick overview:

### Vercel (Recommended)

```bash
# Install CLI
npm i -g vercel

# Deploy (follow prompts)
vercel

# Add your API key
vercel env add GROQ_API_KEY

# Promote to production
vercel --prod
```

The `vercel.json` routes every request through `app.py` via the `@vercel/python` builder:

```json
{
  "version": 2,
  "builds": [{ "src": "app.py", "use": "@vercel/python" }],
  "routes": [{ "src": "/(.*)", "dest": "app.py" }]
}
```

### Other Platforms

Any platform that can run a Python WSGI/ASGI app works. Set the three environment variables listed above and run:

```bash
gunicorn app:app
```

---

## 🧪 Testing

Unit tests for the astrological calculation engine are located in `tests/astro.test.js` and use Node.js's built-in `assert` module (no external test framework required).

### Run tests

```bash
npm test
```

### What is tested

| Test | Description |
|---|---|
| `testJulianDate` | Verifies J2000.0 epoch baseline (JD 2451545.0 for 2000-01-01 12:00 UTC) |
| `testPlanetaryLongitude` | Checks Sun and Moon mean longitudes at J2000.0 to 2–3 decimal places |
| `testZodiacNakshatra` | Validates zodiac sign boundary detection, Nakshatra lookup (Bharani at 15°), and Sub Lord assignment |

### Sample fixtures

`fixtures/sample_input.json` — a complete birth-details payload for Aanya Sharma (Mumbai, 1995-08-15, 10:30 IST).

`fixtures/sample_output.json` — the corresponding expected chart output for regression testing.

---

## 🤝 Contributing

Contributions are welcome!

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/AmazingFeature`
3. Make your changes and add tests where relevant
4. Commit: `git commit -m 'Add some AmazingFeature'`
5. Push: `git push origin feature/AmazingFeature`
6. Open a Pull Request

Please keep PRs focused and minimal. For large changes, open an issue first to discuss the approach.

---

## 📄 License

This project is licensed under the **MIT License**.

---

## 🙏 Acknowledgments

- Swiss Ephemeris mean longitude algorithms adapted for JavaScript
- [Groq](https://groq.com) for fast LLM inference, TTS, and STT APIs
- [OpenStreetMap Nominatim](https://nominatim.openstreetmap.org) for free geocoding
- [Lucide Icons](https://lucide.dev) for the clean SVG icon set
- The Vedic and KP astrology community for centuries of accumulated wisdom

---

## ⚠️ Disclaimer

This application is for **entertainment and educational purposes only**. Astrological readings should not be used as a substitute for professional advice regarding health, finances, legal matters, or any major life decisions. Always consult qualified professionals for serious matters.

---

## 📧 Contact

For questions, suggestions, or support, please [open an issue on GitHub](https://github.com/gauravbatule/astrix/issues).

---

**Made with 🌟 and ✨ by combining ancient wisdom with modern technology**
