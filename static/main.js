/* ═══════════════════════════════════════════════════════════════
   Astrix – main.js  (complete rewrite)
   ═══════════════════════════════════════════════════════════════ */

const $ = id => document.getElementById(id);
let chartRenderer = null;
let chartSelector = null;
let chartModulesLoaded = false;
let activeChartType = 'D1';

// ── Constants ─────────────────────────────────────────────────
const SERVICES = [
  { id: 'vedic',      name: 'Vedic',           icon: 'sun',         desc: 'Traditional Jyotish' },
  { id: 'kp',         name: 'KP System',       icon: 'target',      desc: 'Krishnamurti Paddhati' },
  { id: 'lal_kitab',  name: 'Lal Kitab',       icon: 'book-open',   desc: 'Red Book remedies' },
  { id: 'nadi',       name: 'Nadi',            icon: 'scroll',      desc: 'Palm leaf reading' },
  { id: 'numerology', name: 'Numerology',      icon: 'hash',        desc: 'Number vibrations' },
  { id: 'tarot',      name: 'Tarot',           icon: 'layers',      desc: 'Card divination' },
  { id: 'aura',       name: 'Aura',            icon: 'eye',         desc: 'Energy field reading' },
  { id: 'dreams',     name: 'Dream Analysis',  icon: 'cloud-moon',  desc: 'Dream interpretation' },
  { id: 'palmistry',  name: 'Palmistry',       icon: 'hand',        desc: 'Palm line reading' },
  { id: 'mole',       name: 'Mole Reading',    icon: 'circle-dot',  desc: 'Mole astrology' },
  { id: 'face',       name: 'Face Reading',    icon: 'scan-face',   desc: 'Physiognomy' },
];

const QUICK_QUESTIONS = [
  { text: "Today's guidance",      q: 'What does the universe have in store for me today?' },
  { text: 'Career insights',       q: 'What do the planets say about my career right now?' },
  { text: 'Love & relationships',  q: 'Tell me about my love and relationship prospects.' },
  { text: 'Health outlook',        q: 'What should I be aware of regarding my health?' },
  { text: 'Financial forecast',    q: 'What is my financial outlook based on my chart?' },
  { text: 'Lucky period',          q: 'When is my next lucky period coming?' },
];

const BOOKS = [
  { title:'Brihat Parashara Hora Shastra', author:'Sage Parashara', cats:['vedic','predictive'], ai:true,
    desc:'Foundational classical manual for Vedic natal & predictive rules.' },
  { title:'Phaladeepika', author:'Mantreshwara', cats:['vedic','predictive'], ai:true,
    desc:'Classic system of rules for interpretation and predictive technique.' },
  { title:'Jataka Parijata', author:'Vaidyanatha Dikshita', cats:['vedic'], ai:true,
    desc:'Comprehensive Vedic natal manual with detailed planetary combinations.' },
  { title:'Saravali', author:'Kalyana Varma', cats:['vedic'], ai:true,
    desc:'Extensive classical reference covering all aspects of natal chart interpretation.' },
  { title:'The Astrology of Personality', author:'Dane Rudhyar', cats:['western'], ai:false,
    desc:'Classic intro to psychological/natal reading.' },
  { title:'Hellenistic Astrology', author:'Chris Brennan', cats:['western','predictive'], ai:true,
    desc:'Modern synthesis of ancient techniques. Sect, time-lord systems, profections.' },
  { title:'Christian Astrology', author:'William Lilly', cats:['horary','western'], ai:true,
    desc:'17th-century practical manual for horary & natal judgement.' },
  { title:'Planets in Transit', author:'Robert Hand', cats:['predictive','western'], ai:true,
    desc:'Detailed interpretive catalogue of planetary transits.' },
];

// ── State ─────────────────────────────────────────────────────
const state = {
  profileId: localStorage.getItem('astrix_profile_id') || null,
  profile: null,
  mode: 'vedic',
  lang: 'english',
  sessionId: null,
  typing: false,
  locCandidates: [],
  selectedLoc: null,
};

// ── Init ──────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  lucide.createIcons();
  initDate();
  renderQuickChips();
  renderServices();
  bindNav();
  bindModePanel();
  bindLanguageToggle();
  bindChat();
  bindOnboarding();
  bindLocationSearch();
  renderLibrary();

  // Check if user is already registered
  if (state.profileId) {
    fetchProfile(state.profileId);
  } else {
    hideLoader();
  }
});

// ── Helpers ───────────────────────────────────────────────────
function hideLoader() { $('appLoader').style.display = 'none'; }
function showLoader(text) {
  $('loaderText').textContent = text || 'Aligning stars...';
  $('appLoader').style.display = 'flex';
}

let toastTimer;
function toast(msg) {
  const t = $('toast');
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), 2800);
}

function initDate() {
  const d = new Date();
  const opts = { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' };
  if ($('dateDisplay')) $('dateDisplay').textContent = d.toLocaleDateString('en-IN', opts);
}

// ── Navigation ────────────────────────────────────────────────
function bindNav() {
  document.querySelectorAll('.nav-btn[data-view]').forEach(btn => {
    btn.addEventListener('click', () => switchView(btn.dataset.view));
  });
}

function switchView(viewId) {
  document.querySelectorAll('.view-panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-btn[data-view]').forEach(b => b.classList.remove('active'));

  const panel = $('view-' + viewId);
  if (panel) panel.classList.add('active');

  const navBtn = document.querySelector(`.nav-btn[data-view="${viewId}"]`);
  if (navBtn) navBtn.classList.add('active');

  if (viewId === 'library') renderLibrary();
  closeModePanel();
  lucide.createIcons();
}

// ── Mode Panel ────────────────────────────────────────────────
function bindModePanel() {
  $('modeToggleBtn')?.addEventListener('click', toggleModePanel);
  $('modePanelClose')?.addEventListener('click', closeModePanel);
  $('modeSearchInput')?.addEventListener('input', e => renderServices(e.target.value));
}

function bindLanguageToggle() {
  const btn = $('langToggleBtn');
  if (!btn) return;
  btn.classList.toggle('active', state.lang === 'hinglish');
  btn.addEventListener('click', () => {
    state.lang = state.lang === 'hinglish' ? 'english' : 'hinglish';
    btn.classList.toggle('active', state.lang === 'hinglish');
    toast(`Language: ${state.lang === 'hinglish' ? 'Hinglish' : 'English'}`);
  });
}

function toggleModePanel() {
  $('modePanel').classList.toggle('open');
}
function closeModePanel() {
  $('modePanel').classList.remove('open');
}

function renderServices(filter = '') {
  const list = $('serviceList');
  if (!list) return;
  list.innerHTML = '';

  const filtered = SERVICES.filter(s =>
    s.name.toLowerCase().includes(filter.toLowerCase()) ||
    s.id.toLowerCase().includes(filter.toLowerCase())
  );

  filtered.forEach(s => {
    const btn = document.createElement('button');
    btn.className = 'svc-btn' + (s.id === state.mode ? ' active' : '');
    btn.innerHTML = `
      <div class="svc-icon"><i data-lucide="${s.icon}"></i></div>
      <div class="svc-info">
        <span class="svc-name">${s.name}</span>
        <span class="svc-desc">${s.desc}</span>
      </div>
    `;
    btn.addEventListener('click', () => selectMode(s.id));
    list.appendChild(btn);
  });
  lucide.createIcons();
}

function selectMode(id) {
  state.mode = id;
  const svc = SERVICES.find(s => s.id === id);
  if ($('activeModeName')) $('activeModeName').textContent = svc?.name || 'Oracle';
  renderServices();
  closeModePanel();
  toast(`Mode: ${svc?.name || id}`);
}

// ── Quick Chips ───────────────────────────────────────────────
function renderQuickChips() {
  const row = $('quickChips');
  if (!row) return;
  row.innerHTML = QUICK_QUESTIONS.map(q =>
    `<button class="chip-btn" data-q="${q.q}">${q.text}</button>`
  ).join('');
  row.querySelectorAll('.chip-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      switchView('chat');
      $('chatInput').value = btn.dataset.q;
      handleSend();
    });
  });
}

// ── Onboarding ────────────────────────────────────────────────
let currentStep = 1;

function bindOnboarding() {
  $('beginBtn')?.addEventListener('click', () => {
    currentStep = 1;
    updateStepDots();
    showStep(1);
    $('onboardingModal').classList.remove('hidden');
    lucide.createIcons();
  });

  $('onboardForm')?.addEventListener('submit', async e => {
    e.preventDefault();
    await submitOnboarding();
  });
}

function goStep(step) {
  if (step > currentStep) {
    if (currentStep === 1) {
      const name = $('nameInput')?.value?.trim();
      if (!name || name.length < 2) { toast('Please enter your name.'); $('nameInput')?.focus(); return; }
    }
    if (currentStep === 2) {
      if (!$('birthDate')?.value) { toast('Enter your birth date.'); return; }
      if (!$('birthTime')?.value) { toast('Enter your birth time.'); return; }
    }
  }
  currentStep = step;
  showStep(step);
  updateStepDots();
  lucide.createIcons();
}
window.goStep = goStep;

function showStep(n) {
  document.querySelectorAll('.onboard-step').forEach(s => s.classList.remove('active'));
  const target = document.querySelector(`.onboard-step[data-step="${n}"]`);
  if (target) target.classList.add('active');
}

function updateStepDots() {
  document.querySelectorAll('.step-dot').forEach(d => {
    const s = parseInt(d.dataset.s);
    d.className = 'step-dot';
    if (s === currentStep) d.classList.add('active');
    else if (s < currentStep) d.classList.add('done');
  });
}

async function submitOnboarding() {
  const name = $('nameInput')?.value?.trim();
  const date = $('birthDate')?.value;
  const time = $('birthTime')?.value;
  const lat = $('latField')?.value;
  const lon = $('lonField')?.value;
  const place = $('placeLabelField')?.value || $('locationSearch')?.value;
  const referral = $('referralInput')?.value?.trim();
  const localDateTime = new Date(`${date}T${time}`);
  const timezoneOffsetMin = Number.isNaN(localDateTime.getTime())
    ? new Date().getTimezoneOffset()
    : localDateTime.getTimezoneOffset();

  if (!name || !date || !time) { toast('Fill in all required fields.'); return; }
  if (!lat || !lon) { toast('Please select a location from the dropdown.'); return; }

  showLoader('Casting your natal chart...');
  $('onboardingModal').classList.add('hidden');

  try {
    const res = await fetch('/api/onboard', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name, birth_date: date, birth_time: time,
        lat: parseFloat(lat), lon: parseFloat(lon),
        place_label: place, referral_code: referral,
        timezone_offset_min: timezoneOffsetMin
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Onboarding failed');
    state.profileId = data.profile_id;
    localStorage.setItem('astrix_profile_id', data.profile_id);
    state.profile = data.profile || data;
    enterApp();
    toast('Welcome, ' + name + '! ✨');
  } catch (err) {
    hideLoader();
    $('onboardingModal').classList.remove('hidden');
    $('onboardError').textContent = err.message;
    $('onboardError').style.display = 'block';
    toast(err.message);
  }
}

// ── Location Search ───────────────────────────────────────────
let locDebounce;
function bindLocationSearch() {
  $('locationSearch')?.addEventListener('input', e => {
    clearTimeout(locDebounce);
    const q = e.target.value.trim();
    if (q.length < 3) { $('locationSuggestions').style.display = 'none'; return; }
    locDebounce = setTimeout(() => searchLocation(q), 350);
  });
}

async function searchLocation(q) {
  try {
    const res = await fetch(`https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(q)}&limit=5`);
    const results = await res.json();
    const dd = $('locationSuggestions');
    if (!results.length) { dd.style.display = 'none'; return; }
    dd.style.display = 'block';
    dd.innerHTML = results.map((r, i) =>
      `<div class="suggestion-item" data-idx="${i}">${r.display_name}</div>`
    ).join('');
    dd.querySelectorAll('.suggestion-item').forEach(item => {
      item.addEventListener('click', () => {
        const r = results[parseInt(item.dataset.idx)];
        $('locationSearch').value = r.display_name;
        $('latField').value = r.lat;
        $('lonField').value = r.lon;
        $('placeLabelField').value = r.display_name;
        state.selectedLoc = r;
        dd.style.display = 'none';
      });
    });
  } catch { /* fail silently */ }
}

// ── Profile Fetch ─────────────────────────────────────────────
async function fetchProfile(id) {
  try {
    const res = await fetch(`/api/profile/${id}`);
    if (!res.ok) throw new Error();
    state.profile = await res.json();
    enterApp();
  } catch {
    localStorage.removeItem('astrix_profile_id');
    state.profileId = null;
    hideLoader();
  }
}

function enterApp() {
  $('landingPage').style.opacity = '0';
  setTimeout(() => {
    $('landingPage').style.display = 'none';
    $('appContainer').classList.remove('hidden');
    populateProfile();
    initChartWorkspace();
    hideLoader();
    lucide.createIcons();
  }, 500);
}

function populateProfile() {
  const p = state.profile;
  if (!p) return;
  const birth = p.birth_details || {};
  $('pName').textContent = p.name || '—';
  $('pLocation').textContent = p.place_label || birth.place_label || '—';
  $('pDate').textContent = p.birth_date || birth.date || '—';
  $('pTime').textContent = p.birth_time || birth.time || '—';
  $('pQuestions').textContent = p.questions_remaining ?? '5';
  $('pReferral').textContent = p.referral_code || '—';
  $('pId').textContent = state.profileId || '—';
}

async function initChartWorkspace() {
  if (!state.profile?.chart) return;
  try {
    if (!chartModulesLoaded) {
      const [rendererModule, selectorModule] = await Promise.all([
        import('/static/chart_renderer.js'),
        import('/static/chart_selector.js'),
      ]);
      chartRenderer = new rendererModule.ChartRenderer('chartContainer');
      chartSelector = new selectorModule.ChartSelector('chartSelectorArea', (chartType) => {
        activeChartType = chartType;
        renderChart(chartType);
      });
      chartSelector.render();
      chartModulesLoaded = true;
    }
    renderChart(activeChartType);
  } catch (err) {
    console.error('Failed to initialize chart workspace:', err);
  }
}

function renderChart(chartType = 'D1') {
  if (!chartRenderer || !state.profile?.chart) return;
  chartRenderer.render(state.profile.chart, chartType);
}

// ── Chat ──────────────────────────────────────────────────────
function bindChat() {
  $('sendBtn')?.addEventListener('click', handleSend);
  $('chatInput')?.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
  });
  // Auto-resize textarea
  $('chatInput')?.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 100) + 'px';
  });
  // Image upload
  $('imageUpload')?.addEventListener('change', handleImageUpload);
}

function addMsg(role, text) {
  const div = document.createElement('div');
  div.className = `msg ${role}`;
  if (role === 'assistant') {
    // Typewriter effect
    let i = 0;
    const speed = 15;
    function type() {
      if (i < text.length) {
        div.textContent += text.charAt(i);
        i++;
        $('chatMessages').scrollTop = $('chatMessages').scrollHeight;
        setTimeout(type, speed);
      }
    }
    type();
  } else {
    div.textContent = text;
  }
  $('chatMessages').appendChild(div);
  $('chatMessages').scrollTo({ top: $('chatMessages').scrollHeight, behavior: 'smooth' });
}

function showTyping() { $('typingIndicator')?.classList.add('show'); state.typing = true; }
function hideTyping() { $('typingIndicator')?.classList.remove('show'); state.typing = false; }

async function handleSend() {
  const input = $('chatInput');
  const text = input.value.trim();
  if (!text || state.typing) return;
  if (!state.profileId) { toast('Please create your profile first.'); return; }

  addMsg('user', text);
  input.value = '';
  input.style.height = 'auto';
  showTyping();

  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: text,
        profile_id: state.profileId,
        user_id: state.profileId,
        service_mode: state.mode,
        language: state.lang,
        session_id: state.sessionId || '',
      }),
    });
    hideTyping();
    const data = await res.json();
    if (!res.ok) { addMsg('assistant', data.error || 'The stars are silent.'); return; }
    if (data.session_id) state.sessionId = data.session_id;
    if (data.remaining !== undefined) $('pQuestions').textContent = data.remaining;
    addMsg('assistant', data.response);
  } catch (err) {
    hideTyping();
    addMsg('assistant', 'Connection lost. Please try again.');
    console.error('Chat error:', err);
  }
}

async function handleImageUpload(e) {
  const file = e.target.files?.[0];
  if (!file) return;
  if (!state.profileId) { toast('Please create your profile first.'); return; }

  const reader = new FileReader();
  reader.onload = async function(ev) {
    const base64 = ev.target.result;
    addMsg('user', `📸 [Image uploaded: ${file.name}]`);
    showTyping();
    try {
      const res = await fetch('/api/analyze-image', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          image: base64,
          profile_id: state.profileId,
          service_mode: state.mode,
        }),
      });
      hideTyping();
      const data = await res.json();
      if (data.error) { addMsg('assistant', data.error); return; }
      addMsg('assistant', data.analysis || data.response || JSON.stringify(data));
    } catch (err) {
      hideTyping();
      addMsg('assistant', 'Image analysis failed.');
    }
  };
  reader.readAsDataURL(file);
  e.target.value = ''; // reset
}

// ── Library ───────────────────────────────────────────────────
let activeFilter = 'all';

function renderLibrary(filter) {
  if (filter !== undefined) activeFilter = filter;
  renderLibFilters();

  const grid = $('libGrid');
  if (!grid) return;
  const books = activeFilter === 'all' ? BOOKS : BOOKS.filter(b => b.cats.includes(activeFilter));

  grid.innerHTML = books.map(b => `
    <div class="book-card glass">
      <div class="book-title">${b.title}</div>
      <div class="book-author">${b.author}</div>
      <div class="book-desc">${b.desc}</div>
      <div class="book-tags">
        ${b.cats.map(c => `<span class="book-tag">${c}</span>`).join('')}
      </div>
      ${b.ai ? '<div class="ai-badge"><i data-lucide="sparkles"></i> AI-Integrated</div>' : ''}
    </div>
  `).join('');
  lucide.createIcons();
}

function renderLibFilters() {
  const el = $('libFilters');
  if (!el) return;
  const cats = ['all', ...new Set(BOOKS.flatMap(b => b.cats))];
  el.innerHTML = cats.map(c =>
    `<button class="filter-btn${c === activeFilter ? ' active' : ''}" data-cat="${c}">${c}</button>`
  ).join('');
  el.querySelectorAll('.filter-btn').forEach(btn => {
    btn.addEventListener('click', () => renderLibrary(btn.dataset.cat));
  });
}
