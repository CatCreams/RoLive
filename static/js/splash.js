// Location: static/js/splash.js
const KEY = 'rolive-splash';
const MIN_MS = 1600;   // minimal tampil
const MAX_MS = 4000;   // batas paling lama kalau halaman lambat

const root = document.documentElement;
const el = document.getElementById('splash');

if (el && root.classList.contains('splash-on')) {
  const start = performance.now();
  let done = false;

  const finish = () => {
    if (done) return;
    done = true;
    el.classList.add('hide');
    try { sessionStorage.setItem(KEY, '1'); } catch { }
    setTimeout(() => {
      root.classList.remove('splash-on');
      el.remove();
    }, 600);
  };

  const loaded = new Promise((resolve) => {
    if (document.readyState === 'complete') resolve();
    else window.addEventListener('load', resolve, { once: true });
  });

  loaded.then(() => {
    const left = Math.max(0, MIN_MS - (performance.now() - start));
    setTimeout(finish, left);
  });

  setTimeout(finish, MAX_MS);
}