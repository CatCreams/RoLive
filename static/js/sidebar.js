// Location: static/js/sidebar.js
const STORAGE_KEY = 'rolive-sidebar-collapsed';
const mobileMQ = window.matchMedia(
  '(max-width: 900px), (max-height: 500px) and (orientation: landscape)'
);

function initSidebar() {
  const sidebar = document.getElementById('sidebar');
  const toggle = document.getElementById('sidebar-toggle');
  if (!sidebar || !toggle) return;

  // tombol menu + backdrop khusus mobile (dibuat sekali, dipakai semua halaman)
  const menuBtn = document.createElement('button');
  menuBtn.className = 'mobile-menu-btn';
  menuBtn.type = 'button';
  menuBtn.setAttribute('aria-label', 'Buka menu');
  menuBtn.innerHTML =
    '<svg class="toggle-ic" viewBox="0 0 24 24"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg>';
  const backdrop = document.createElement('div');
  backdrop.className = 'sidebar-backdrop';
  document.body.append(menuBtn, backdrop);

  const setOpen = (open) => {
    sidebar.classList.toggle('open', open);
    backdrop.classList.toggle('show', open);
  };

  // mode collapsed hanya berlaku di desktop
  const applyDesktop = () => {
    const collapsed = !mobileMQ.matches && localStorage.getItem(STORAGE_KEY) === '1';
    sidebar.classList.toggle('collapsed', collapsed);
  };

  applyDesktop();

  toggle.addEventListener('click', () => {
    if (mobileMQ.matches) {
      setOpen(false);
      return;
    }
    const collapsed = !sidebar.classList.contains('collapsed');
    sidebar.classList.toggle('collapsed', collapsed);
    localStorage.setItem(STORAGE_KEY, collapsed ? '1' : '0');
  });

  menuBtn.addEventListener('click', () => setOpen(true));
  backdrop.addEventListener('click', () => setOpen(false));
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') setOpen(false);
  });

  mobileMQ.addEventListener('change', () => {
    setOpen(false);
    applyDesktop();
  });
}

document.addEventListener('DOMContentLoaded', initSidebar);