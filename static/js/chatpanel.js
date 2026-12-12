// Location: static/js/chatpanel.js
import { CHAT_POLL_MS, CHAT_SEEN_MAX } from './config.js';
import { esc, avatarMarkup } from './utils.js';

const $ = (id) => document.getElementById(id);

let activeUsername = null;
let pollTimer = null;
const seen = new Set();

function messageRow(ev) {
  const host = ev.senderUid && ev.senderUid === ev.username;
  const name = host
    ? `${esc(ev.username)} <span class="chat-host">(host)</span>`
    : esc(ev.sender || '—');

  return `
    <li class="chat-row">
      ${avatarMarkup(ev.senderUid || ev.sender || '?')}
      <div class="chat-who">
        <div class="chat-name">${name}</div>
        <div class="chat-msg">${esc(ev.message || '')}</div>
      </div>
    </li>`;
}

function renderNew(events) {
  const list = $('chat-messages');
  let appended = false;

  for (const ev of events) {
    const key = ev.eventId;
    if (!key || seen.has(key)) continue;
    seen.add(key);
    if (seen.size > CHAT_SEEN_MAX) seen.delete(seen.values().next().value);

    list.querySelector('.muted-empty')?.remove();
    list.insertAdjacentHTML('beforeend', messageRow(ev));
    appended = true;
  }

  if (appended) list.scrollTop = list.scrollHeight;
}

async function poll() {
  if (!activeUsername) return;
  try {
    const r = await fetch(`/api/events?username=${encodeURIComponent(activeUsername)}&type=chat`);
    if (!r.ok) return;
    renderNew(await r.json());
  } catch (e) {
    console.warn(e);
  }
}

export function openChatPanel(username) {
  activeUsername = username;
  seen.clear();
  $('chat-panel-title').textContent = `@${username}`;
  $('chat-messages').innerHTML = '<li class="muted-empty">Memuat chat...</li>';
  $('chat-panel').classList.add('open');

  poll();
  clearInterval(pollTimer);
  pollTimer = setInterval(poll, CHAT_POLL_MS);
}

export function closeChatPanel() {
  activeUsername = null;
  clearInterval(pollTimer);
  pollTimer = null;
  $('chat-panel').classList.remove('open');
}

export function initChatPanel() {
  $('chat-panel-close').addEventListener('click', closeChatPanel);
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeChatPanel();
  });
}