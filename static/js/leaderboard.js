// Location: static/js/leaderboard.js
import { LB_POLL_MS, LB_STREAMERS_POLL_MS, LB_LIMIT, LB_DEFAULT_PERIOD, MEDALS } from './config.js';
import { esc, fmt, avatarMarkup } from './utils.js';

const $ = (id) => document.getElementById(id);
const state = { scope: 'global', period: LB_DEFAULT_PERIOD };
let knownStreamers = [];

function endpoint() {
  const base = state.scope === 'global'
    ? '/api/leaderboard/global'
    : `/api/leaderboard/${encodeURIComponent(state.scope)}`;
  return `${base}?period=${state.period}&limit=${LB_LIMIT}`;
}

function row(entry) {
  const top = entry.rank <= 3 ? `rank-${entry.rank}` : '';
  return `
    <li class="lb-row ${top}">
      <div class="lb-rank">${MEDALS[entry.rank] || entry.rank}</div>
      ${avatarMarkup(entry.uid)}
      <div class="lb-who">
        <div class="lb-name">${esc(entry.name)}</div>
        <div class="lb-uid">@${esc(entry.uid)}</div>
      </div>
      <div class="lb-coins">💎 ${fmt(entry.coins)}</div>
    </li>`;
}

async function loadBoard() {
  try {
    const r = await fetch(endpoint());
    if (!r.ok) return;
    const entries = await r.json();
    $('lb-list').innerHTML = entries.length
      ? entries.map(row).join('')
      : '<li class="muted-empty">Menunggu gift pertama...</li>';
  } catch (e) {
    console.warn(e);
  }
}

async function loadTopGift() {
  try {
    const r = await fetch('/api/leaderboard/global?period=all&limit=1');
    if (!r.ok) return;
    const [first] = await r.json();
    $('st-topgift').textContent = fmt(first?.coins || 0);
  } catch { }
}

async function loadStreamers() {
  try {
    const r = await fetch('/api/leaderboard/streamers');
    if (!r.ok) return;
    const list = await r.json();
    if (JSON.stringify(list) === JSON.stringify(knownStreamers)) return;
    knownStreamers = list;
    const select = $('lb-scope');
    select.innerHTML = '<option value="global">Global</option>'
      + list.map((s) => `<option value="${esc(s)}">@${esc(s)}</option>`).join('');
    select.value = list.includes(state.scope) ? state.scope : 'global';
  } catch (e) {
    console.warn(e);
  }
}

export function initLeaderboard() {
  document.querySelectorAll('#lb-period .seg-btn').forEach((b) => {
    b.classList.toggle('active', b.dataset.period === state.period);
  });

  $('lb-scope').addEventListener('change', (e) => {
    state.scope = e.target.value;
    loadBoard();
  });

  $('lb-period').addEventListener('click', (e) => {
    const btn = e.target.closest('.seg-btn');
    if (!btn) return;
    state.period = btn.dataset.period;
    document.querySelectorAll('#lb-period .seg-btn').forEach((b) => b.classList.toggle('active', b === btn));
    loadBoard();
  });

  const refresh = () => { loadBoard(); loadTopGift(); };
  loadStreamers();
  refresh();
  setInterval(refresh, LB_POLL_MS);
  setInterval(loadStreamers, LB_STREAMERS_POLL_MS);
}