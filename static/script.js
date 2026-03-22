// ── DOM REFERENCES ──
const chatArea = document.getElementById('chatArea');
const heroEl   = document.getElementById('hero');
const msgInput = document.getElementById('msg');
let firstMsg = true;


// ── AUTO-RESIZE TEXTAREA ──
msgInput.addEventListener('input', () => {
  msgInput.style.height = 'auto';
  msgInput.style.height = Math.min(msgInput.scrollHeight, 120) + 'px';
});


// ── KEYBOARD: Enter = send, Shift+Enter = newline ──
msgInput.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    send();
  }
});


// ── SUGGESTION CHIPS ──
function fillPrompt(text) {
  msgInput.value = text;
  msgInput.dispatchEvent(new Event('input'));
  msgInput.focus();
}


// ── SHOW CHAT (hide hero on first message) ──
function showChat() {
  if (firstMsg) {
    heroEl.classList.add('hidden');
    chatArea.classList.add('visible');
    firstMsg = false;
  }
}


// ── ESCAPE HTML ──
function escHtml(str) {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/\n/g, '<br>');
}


// ── APPEND MESSAGE BUBBLE ──
function appendMsg(role, text) {
  const row = document.createElement('div');
  row.className = `msg-row ${role}`;

  if (role === 'user') {
    row.innerHTML = `<div class="bubble">${escHtml(text)}</div>`;
  } else {
    row.innerHTML = `
      <div class="bubble">
        <div class="bot-icon">✦</div>
        <div class="bot-text">${text}</div>
      </div>`;
  }

  chatArea.appendChild(row);
  chatArea.scrollTop = chatArea.scrollHeight;
}


// ── TYPING INDICATOR ──
function showTyping() {
  const row = document.createElement('div');
  row.className = 'msg-row bot';
  row.id = 'typing';

  row.innerHTML = `
    <div class="bubble">
      <div class="bot-icon">✦</div>
      <div class="bot-text">
        <div class="typing"><span></span><span></span><span></span></div>
      </div>
    </div>`;

  chatArea.appendChild(row);
  chatArea.scrollTop = chatArea.scrollHeight;
}

function removeTyping() {
  const t = document.getElementById('typing');
  if (t) t.remove();
}


// ── MAIN SEND FUNCTION ──
async function send() {

  const text = msgInput.value.trim();
  if (!text) return;

  msgInput.value = '';
  msgInput.style.height = 'auto';

  showChat();
  appendMsg('user', text);
  showTyping();

  try {

    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text })
    });

    if (!res.ok) {
      removeTyping();
      appendMsg('bot', "⚠️ Server error. Please try again.");
      return;
    }

    const data = await res.json();
    removeTyping();

    const reply = data.reply || "Sorry, answer nahi mila.";
    appendMsg('bot', escHtml(reply));

  } catch (err) {
    removeTyping();
    appendMsg('bot', "⚠️ Server not connected. Try again.");
  }
}