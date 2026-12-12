// Location: static/js/dashboard.js
import { DASH_POLL_MS, EVENT_POLL_MS, EVENT_TAIL, FEED_MAX, SEEN_MAX } from './config.js';
import { esc, fmt, relTime, avatarMarkup } from './utils.js';
import { openChatPanel } from './chatpanel.js';

const $ = (id) => document.getElementById(id);
const seen = new Set();

function streamerCard(s) {
  const st = s.stats || {};
  return `
    <a class="sc" href="https://www.tiktok.com/@${encodeURIComponent(s.username)}/live" target="_blank" rel="noopener">
      <span class="live-ribbon">LIVE</span>
      <button class="sc-chat-btn" type="button" data-username="${esc(s.username)}" aria-label="Lihat chat">💬</button>
      ${avatarMarkup(s.username, 'av-lg')}
      <div class="sc-info">
        <div class="sc-name">@${esc(s.username)}</div>
        <div class="sc-meta">👁️ ${s.viewer_count != null ? fmt(s.viewer_count) : '—'} · 🎁 ${fmt(st.gift || 0)} · ❤️ ${fmt(st.like || 0)}</div>
      </div>
    </a>`;
}

function topStreamerRow(s) {
  return `
    <li class="ts-row">
      ${avatarMarkup(s.username)}
      <div class="ts-who"><div class="ts-name">@${esc(s.username)}</div></div>
      <div class="ts-val">👁️ ${s.viewer_count != null ? fmt(s.viewer_count) : '—'}</div>
    </li>`;
}

function renderSessions(sessions) {
  const live = sessions.filter((s) => s.connected);
  const ranked = [...live].sort((a, b) => (b.viewer_count || 0) - (a.viewer_count || 0));
  const gifts = sessions.reduce((sum, s) => sum + (s.stats?.gift || 0), 0);

  $('st-live').textContent = live.length;
  $('st-gifts').textContent = fmt(gifts);
  $('st-topstreamer').textContent = ranked[0] ? `@${ranked[0].username}` : '—';
  $('live-count').textContent = `${live.length} streamer`;
  $('global-badge').className = live.length ? 'pill on' : 'pill off';
  $('badge-text').textContent = `${live.length} Live`;

  $('sgrid').innerHTML = live.length
    ? live.map(streamerCard).join('')
    : '<div class="empty">Belum ada streamer yang live.</div>';
  $('ts-list').innerHTML = ranked.length
    ? ranked.map(topStreamerRow).join('')
    : '<li class="muted-empty">Belum ada streamer live.</li>';
}

function addGift(ev) {
  if (ev.type !== 'gift') return;
  const key = ev.eventId || `${ev.timestamp}-${ev.senderUid}-${ev.giftName}`;
  if (seen.has(key)) return;
  seen.add(key);
  if (seen.size > SEEN_MAX) seen.delete(seen.values().next().value);

  const feed = $('feed');
  feed.querySelector('.muted-empty')?.remove();

  const row = document.createElement('li');
  row.className = 'gf-row';
  row.innerHTML = `
    ${avatarMarkup(ev.senderUid || ev.sender || '?')}
    <div class="gf-who">
      <div class="gf-name">${esc(ev.sender || '—')}</div>
      <div class="gf-gift">🎁 ${esc(ev.giftName || 'unknown')} × ${Number(ev.count) || 1}</div>
      <div class="gf-sub">via @${esc(ev.username || '?')} · ${esc(relTime(ev.timestamp))}</div>
    </div>`;
  feed.insertBefore(row, feed.firstChild);
  if (feed.children.length > FEED_MAX) feed.removeChild(feed.lastChild);
}

async function fetchDashboard() {
  try {
    const r = await fetch('/api/dashboard');
    if (!r.ok) return;
    const d = await r.json();
    renderSessions(d.sessions || []);
    $('rb-playing').textContent = fmt(d.roblox?.playing ?? 0);
    $('rb-link').href = d.roblox?.url || '#';
  } catch (e) {
    console.warn(e);
  }
}

async function fetchEvents() {
  try {
    const r = await fetch('/api/events');
    if (!r.ok) return;
    (await r.json()).slice(-EVENT_TAIL).forEach(addGift);
  } catch { }
}

export function initDashboard() {
  $('sgrid').addEventListener('click', (e) => {
    const btn = e.target.closest('.sc-chat-btn');
    if (!btn) return;
    e.preventDefault();
    e.stopPropagation();
    openChatPanel(btn.dataset.username);
  });

  fetchDashboard();
  fetchEvents();
  setInterval(fetchDashboard, DASH_POLL_MS);
  setInterval(fetchEvents, EVENT_POLL_MS);
}