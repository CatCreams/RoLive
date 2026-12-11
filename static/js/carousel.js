// Location: static/js/carousel.js
import { BANNERS, CAROUSEL_MS } from './config.js';
import { esc } from './utils.js';

export function initCarousel() {
  const root = document.getElementById('carousel');
  const track = document.getElementById('slides');
  const slides = BANNERS.length
    ? BANNERS.map((b) => {
      const img = `<img src="${esc(b.src)}" alt="" loading="lazy">`;
      return b.href
        ? `<a class="slide" href="${esc(b.href)}" target="_blank" rel="noopener">${img}</a>`
        : `<div class="slide">${img}</div>`;
    })
    : [`<div class="slide fallback"><div><b>RoLive</b><span>TikTok Interactive Games</span></div></div>`];

  track.innerHTML = slides.join('');
  if (slides.length < 2) {
    root.classList.add('single');
    return;
  }

  let index = 0;
  const go = (i) => {
    index = (i + slides.length) % slides.length;
    track.style.transform = `translateX(-${index * 100}%)`;
  };
  let timer = setInterval(() => go(index + 1), CAROUSEL_MS);
  const bump = (i) => {
    go(i);
    clearInterval(timer);
    timer = setInterval(() => go(index + 1), CAROUSEL_MS);
  };
  document.getElementById('car-prev').addEventListener('click', () => bump(index - 1));
  document.getElementById('car-next').addEventListener('click', () => bump(index + 1));
}