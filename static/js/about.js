// Location: static/js/about.js
const tabsEl = document.getElementById('tabs');
const indicator = document.getElementById('tab-indicator');
const panelsEl = document.getElementById('tab-panels');
const buttons = [...tabsEl.querySelectorAll('.tab-btn')];

function moveIndicator(btn) {
  indicator.style.width = `${btn.offsetWidth}px`;
  indicator.style.transform = `translateX(${btn.offsetLeft}px)`;
}

function activateTab(name) {
  const btn = buttons.find((b) => b.dataset.tab === name);
  if (!btn || btn.classList.contains('active')) return;

  buttons.forEach((b) => b.classList.toggle('active', b === btn));
  moveIndicator(btn);

  const panels = [...panelsEl.querySelectorAll('.tab-panel')];
  const current = panels.find((p) => p.classList.contains('active'));
  const next = panels.find((p) => p.dataset.panel === name);
  if (!next || next === current) return;

  current?.classList.remove('active', 'switching');
  next.classList.add('active', 'switching');
  next.addEventListener('animationend', () => next.classList.remove('switching'), { once: true });
}

tabsEl.addEventListener('click', (e) => {
  const btn = e.target.closest('.tab-btn');
  if (btn) activateTab(btn.dataset.tab);
});

window.addEventListener('load', () => {
  const active = buttons.find((b) => b.classList.contains('active'));
  if (active) moveIndicator(active);
});

window.addEventListener('resize', () => {
  const active = buttons.find((b) => b.classList.contains('active'));
  if (active) moveIndicator(active);
});

fetch('/api/dashboard')
  .then((r) => (r.ok ? r.json() : null))
  .then((d) => {
    if (!d) return;
    const link = document.getElementById('rb-link');
    const playing = document.getElementById('rb-playing');
    if (link && d.roblox?.url) link.href = d.roblox.url;
    if (playing) playing.textContent = d.roblox?.playing ?? 0;
  })
  .catch(() => {});