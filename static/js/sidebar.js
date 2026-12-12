// Location: static/js/sidebar.js
const STORAGE_KEY = 'rolive-sidebar-collapsed';

function applyState(collapsed) {
  document.getElementById('sidebar')?.classList.toggle('collapsed', collapsed);
}

function initSidebar() {
  const sidebar = document.getElementById('sidebar');
  const toggle = document.getElementById('sidebar-toggle');
  if (!sidebar || !toggle) return;

  applyState(localStorage.getItem(STORAGE_KEY) === '1');

  toggle.addEventListener('click', () => {
    const collapsed = !sidebar.classList.contains('collapsed');
    applyState(collapsed);
    localStorage.setItem(STORAGE_KEY, collapsed ? '1' : '0');
  });
}

document.addEventListener('DOMContentLoaded', initSidebar);