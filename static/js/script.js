// ===========================
// DOM Elements
// ===========================
const locationInput = document.getElementById('locationInput');
const suggestionsDropdown = document.getElementById('suggestionsDropdown');
const generateBtn = document.getElementById('generateBtn');
const voiceBtn = document.getElementById('voiceBtn');
const themeToggle = document.getElementById('themeToggle');
const themeIcon = document.getElementById('themeIcon');
const langToggle = document.getElementById('langToggle');
const langLabel = document.getElementById('langLabel');

const errorMessage = document.getElementById('errorMessage');
const errorText = document.getElementById('errorText');

const qrSection = document.getElementById('qrSection');
const loader = document.getElementById('loader');
const qrResult = document.getElementById('qrResult');
const qrImage = document.getElementById('qrImage');
const qrLocationName = document.getElementById('qrLocationName');
const downloadBtn = document.getElementById('downloadBtn');
const mapsLink = document.getElementById('mapsLink');

const nearbySection = document.getElementById('nearbySection');
const nearbyGrid = document.getElementById('nearbyGrid');

const historySection = document.getElementById('historySection');
const historyList = document.getElementById('historyList');
const clearHistoryBtn = document.getElementById('clearHistoryBtn');

// Chat DOM
const chatFab = document.getElementById('chatFab');
const chatPanel = document.getElementById('chatPanel');
const chatCloseBtn = document.getElementById('chatCloseBtn');
const chatMessages = document.getElementById('chatMessages');
const chatInput = document.getElementById('chatInput');
const chatSendBtn = document.getElementById('chatSendBtn');

// ===========================
// State & Localization
// ===========================
let currentLang = localStorage.getItem('qr-nav-lang') || 'en';
let translations = {};

async function loadTranslations() {
    try {
        const response = await fetch(`/get_translations?lang=${currentLang}`);
        translations = await response.json();
        applyTranslations();
    } catch (err) {
        console.error("Failed to load translations", err);
    }
}

function applyTranslations() {
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        if (translations[key]) {
            el.innerHTML = translations[key];
        }
    });

    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        const key = el.getAttribute('data-i18n-placeholder');
        if (translations[key]) {
            el.setAttribute('placeholder', translations[key]);
        }
    });

    langLabel.textContent = currentLang.toUpperCase();
}

langToggle.addEventListener('click', () => {
    currentLang = currentLang === 'en' ? 'ta' : 'en';
    localStorage.setItem('qr-nav-lang', currentLang);
    loadTranslations();
});

// Load on start
loadTranslations();

// ===========================
// Theme Management
// ===========================
function getStoredTheme() {
    return localStorage.getItem('qr-nav-theme') || 'dark';
}

function setTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('qr-nav-theme', theme);
    themeIcon.textContent = theme === 'dark' ? '🌙' : '☀️';
}

setTheme(getStoredTheme());

themeToggle.addEventListener('click', () => {
    const current = document.documentElement.getAttribute('data-theme');
    setTheme(current === 'dark' ? 'light' : 'dark');
});

// ===========================
// Debounce Utility
// ===========================
function debounce(fn, delay) {
    let timer;
    return (...args) => {
        clearTimeout(timer);
        timer = setTimeout(() => fn(...args), delay);
    };
}

// ===========================
// Auto-suggest
// ===========================
let activeSuggestionIndex = -1;

async function fetchSuggestions(query) {
    if (!query || query.length < 2) {
        hideSuggestions();
        return;
    }

    try {
        const response = await fetch(`/suggest_location?query=${encodeURIComponent(query)}`);
        const suggestions = await response.json();

        if (suggestions.length === 0) {
            hideSuggestions();
            return;
        }

        renderSuggestions(suggestions);
    } catch (err) {
        hideSuggestions();
    }
}

function renderSuggestions(suggestions) {
    suggestionsDropdown.innerHTML = '';
    activeSuggestionIndex = -1;

    suggestions.forEach((location, index) => {
        const li = document.createElement('li');
        li.classList.add('suggestion-item');
        li.textContent = location;
        li.dataset.index = index;

        li.addEventListener('click', () => {
            locationInput.value = location;
            hideSuggestions();
            locationInput.focus();
        });

        suggestionsDropdown.appendChild(li);
    });

    suggestionsDropdown.classList.add('active');
}

function hideSuggestions() {
    suggestionsDropdown.classList.remove('active');
    suggestionsDropdown.innerHTML = '';
    activeSuggestionIndex = -1;
}

locationInput.addEventListener('keydown', (e) => {
    const items = suggestionsDropdown.querySelectorAll('.suggestion-item');
    if (!items.length) return;

    if (e.key === 'ArrowDown') {
        e.preventDefault();
        activeSuggestionIndex = (activeSuggestionIndex + 1) % items.length;
        updateActiveSuggestion(items);
    } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        activeSuggestionIndex = (activeSuggestionIndex - 1 + items.length) % items.length;
        updateActiveSuggestion(items);
    } else if (e.key === 'Enter') {
        if (activeSuggestionIndex >= 0 && items[activeSuggestionIndex]) {
            e.preventDefault();
            locationInput.value = items[activeSuggestionIndex].textContent;
            hideSuggestions();
        }
    } else if (e.key === 'Escape') {
        hideSuggestions();
    }
});

function updateActiveSuggestion(items) {
    items.forEach(item => item.classList.remove('active'));
    if (items[activeSuggestionIndex]) {
        items[activeSuggestionIndex].classList.add('active');
        items[activeSuggestionIndex].scrollIntoView({ block: 'nearest' });
    }
}

const debouncedFetch = debounce(fetchSuggestions, 250);
locationInput.addEventListener('input', (e) => {
    debouncedFetch(e.target.value.trim());
});

document.addEventListener('click', (e) => {
    if (!e.target.closest('.search-wrapper')) {
        hideSuggestions();
    }
});

// ===========================
// Voice Input (Web Speech API)
// ===========================
let recognition = null;

function setupVoiceRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
        voiceBtn.title = 'Voice input not supported in this browser';
        voiceBtn.style.opacity = '0.4';
        voiceBtn.style.cursor = 'not-allowed';
        return;
    }

    recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    
    // Set language dynamically
    recognition.lang = currentLang === 'ta' ? 'ta-IN' : 'en-IN';

    recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        locationInput.value = transcript;
        debouncedFetch(transcript.trim());
        voiceBtn.classList.remove('listening');
    };

    recognition.onerror = () => voiceBtn.classList.remove('listening');
    recognition.onend = () => voiceBtn.classList.remove('listening');
}

setupVoiceRecognition();

voiceBtn.addEventListener('click', () => {
    if (!recognition) return;
    
    // Update lang before start
    recognition.lang = currentLang === 'ta' ? 'ta-IN' : 'en-IN';

    if (voiceBtn.classList.contains('listening')) {
        recognition.stop();
        voiceBtn.classList.remove('listening');
    } else {
        recognition.start();
        voiceBtn.classList.add('listening');
    }
});

// ===========================
// QR & Nearby Places
// ===========================
function showError(messageKey) {
    errorText.textContent = translations[messageKey] || messageKey;
    errorMessage.classList.add('active');
    setTimeout(() => errorMessage.classList.remove('active'), 5000);
}

function hideError() {
    errorMessage.classList.remove('active');
}

async function fetchNearbyPlaces(location) {
    try {
        const res = await fetch(`/nearby_places?location=${encodeURIComponent(location)}&lang=${currentLang}`);
        const places = await res.json();
        
        if (places.length > 0) {
            nearbyGrid.innerHTML = '';
            places.forEach(p => {
                const card = document.createElement('div');
                card.classList.add('nearby-card');
                card.innerHTML = `
                    <div class="nearby-card-name">${p.name}</div>
                    <div class="nearby-card-type">${p.type}</div>
                `;
                nearbyGrid.appendChild(card);
            });
            nearbySection.classList.add('active');
        } else {
            nearbySection.classList.remove('active');
        }
    } catch (e) {
        nearbySection.classList.remove('active');
    }
}

async function generateQR() {
    const location = locationInput.value.trim();
    if (!location) {
        showError('error_empty');
        return;
    }

    hideError();
    nearbySection.classList.remove('active');

    // Show loading
    qrSection.classList.add('active');
    loader.classList.add('active');
    qrResult.classList.remove('active');

    try {
        const response = await fetch('/generate_qr', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ location: location })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || 'error_invalid');
        }

        // Show result
        qrImage.src = data.qr_code_base64;
        
        const locName = currentLang === 'ta' && data.location_ta ? data.location_ta : data.location;
        qrLocationName.textContent = `📍 ${locName}, Tamil Nadu`;
        mapsLink.href = data.maps_url;

        loader.classList.remove('active');
        qrResult.classList.add('active');

        // Fetch nearby places
        fetchNearbyPlaces(data.location);

        // Save to history
        addToHistory(locName, data.maps_url, data.location);

    } catch (err) {
        loader.classList.remove('active');
        qrSection.classList.remove('active');
        showError(err.message === 'error_invalid' ? 'error_invalid' : err.message);
    }
}

generateBtn.addEventListener('click', generateQR);

locationInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && activeSuggestionIndex < 0) {
        generateQR();
    }
});

downloadBtn.addEventListener('click', () => {
    const link = document.createElement('a');
    link.download = `QR_${qrLocationName.textContent.replace(/[^a-zA-Z0-9]/g, '_')}.png`;
    link.href = qrImage.src;
    link.click();
});

// ===========================
// Location History
// ===========================
const HISTORY_KEY = 'qr-nav-history';
const MAX_HISTORY = 10;

function getHistory() {
    try {
        return JSON.parse(localStorage.getItem(HISTORY_KEY)) || [];
    } catch {
        return [];
    }
}

function saveHistory(history) {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(history));
}

function addToHistory(displayName, mapsUrl, rawLocation) {
    let history = getHistory();
    history = history.filter(h => h.raw !== rawLocation);
    history.unshift({
        name: displayName,
        raw: rawLocation,
        url: mapsUrl,
        time: new Date().toLocaleString()
    });
    if (history.length > MAX_HISTORY) history = history.slice(0, MAX_HISTORY);
    saveHistory(history);
    renderHistory();
}

function renderHistory() {
    const history = getHistory();
    if (history.length === 0) {
        historySection.classList.remove('active');
        return;
    }
    historySection.classList.add('active');
    historyList.innerHTML = '';
    history.forEach(item => {
        const li = document.createElement('li');
        li.classList.add('history-item');
        li.innerHTML = `
            <div class="history-item-left">
                <span class="history-item-icon">📍</span>
                <span class="history-item-name">${item.name}</span>
            </div>
            <span class="history-item-time">${item.time}</span>
        `;
        li.addEventListener('click', () => {
            locationInput.value = item.raw;
            locationInput.focus();
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });
        historyList.appendChild(li);
    });
}

clearHistoryBtn.addEventListener('click', () => {
    localStorage.removeItem(HISTORY_KEY);
    renderHistory();
});
renderHistory();

// ===========================
// Chatbot Logic
// ===========================
chatFab.addEventListener('click', () => {
    chatPanel.classList.toggle('active');
});

chatCloseBtn.addEventListener('click', () => {
    chatPanel.classList.remove('active');
});

function addChatMessage(message, isUser = false) {
    const div = document.createElement('div');
    div.classList.add('chat-message');
    if (isUser) div.classList.add('user-message');
    
    div.innerHTML = `
        <div class="chat-avatar">${isUser ? '👤' : '🤖'}</div>
        <div class="chat-bubble">${message}</div>
    `;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function addTypingIndicator() {
    const div = document.createElement('div');
    div.classList.add('chat-message', 'bot-message', 'typing-indicator-msg');
    div.innerHTML = `
        <div class="chat-avatar">🤖</div>
        <div class="chat-bubble chat-typing">
            <div class="chat-typing-dot"></div>
            <div class="chat-typing-dot"></div>
            <div class="chat-typing-dot"></div>
        </div>
    `;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return div;
}

async function sendChatMessage() {
    const text = chatInput.value.trim();
    if (!text) return;
    
    chatInput.value = '';
    addChatMessage(text, true);
    
    const typingMsg = addTypingIndicator();
    
    try {
        const res = await fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text, lang: currentLang })
        });
        const data = await res.json();
        
        typingMsg.remove();
        addChatMessage(data.reply || (currentLang === 'ta' ? "மன்னிக்கவும், பிழை." : "Sorry, an error occurred."));
        
    } catch (e) {
        typingMsg.remove();
        addChatMessage(currentLang === 'ta' ? "மன்னிக்கவும், பிழை." : "Sorry, an error occurred.");
    }
}

chatSendBtn.addEventListener('click', sendChatMessage);
chatInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') sendChatMessage();
});
