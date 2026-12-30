// Light or dark. Uses the choice saved in this browser, or else the device's setting.
let savedTheme = null;
try { savedTheme = localStorage.getItem('theme'); } catch { /* storage is blocked */ }
const deviceIsDark = matchMedia('(prefers-color-scheme: dark)').matches;
document.documentElement.dataset.theme = savedTheme || (deviceIsDark ? 'dark' : 'light');

document.addEventListener('click', event => {
  if (!event.target.closest('.theme')) return;
  const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = theme;
  try { localStorage.setItem('theme', theme); } catch { /* the choice lasts for this page only */ }
});
