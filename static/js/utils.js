// Location: static/js/utils.js
import { GRADIENTS } from './config.js';

const ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };

export function esc(value) {
  return String(value ?? '').replace(/[&<>"']/g, (c) => ESCAPES[c]);
}

export function fmt(n) {
  if (n >= 1e6) return (n / 1e6).toFixed(1) + 'M';
  if (n >= 1e3) return (n / 1e3).toFixed(1) + 'K';
  return String(n);
}

export function initials(name) {
  return String(name).slice(0, 2).toUpperCase();
}

export function gradient(name) {
  let h = 0;
  for (const c of String(name)) h = (h * 31 + c.charCodeAt(0)) & 0xffff;
  const [a, b] = GRADIENTS[h % GRADIENTS.length];
  return `linear-gradient(135deg,${a},${b})`;
}

export function relTime(ts) {
  if (!ts) return '';
  const d = Math.floor(Date.now() / 1000 - ts);
  if (d < 5) return 'baru saja';
  if (d < 60) return `${d}s lalu`;
  if (d < 3600) return `${Math.floor(d / 60)}m lalu`;
  return `${Math.floor(d / 3600)}j lalu`;
}

export function animCount(node, to) {
  const from = parseInt(node.dataset.raw || '0', 10);
  if (from === to) return;
  node.dataset.raw = to;
  const duration = 550;
  const start = performance.now();
  function step(now) {
    const t = Math.min((now - start) / duration, 1);
    const ease = 1 - Math.pow(1 - t, 3);
    node.textContent = fmt(Math.round(from + (to - from) * ease));
    if (t < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}

export function avatarMarkup(uid, extraClass = '') {
  const safe = encodeURIComponent(uid);
  return `
    <div class="av ${extraClass}" style="background:${gradient(uid)}">
      <img src="/api/avatar/${safe}" alt="" loading="lazy"
           onload="this.nextElementSibling.style.display='none'"
           onerror="this.style.display='none'">
      <span class="av-initials">${esc(initials(uid))}</span>
    </div>`;
}