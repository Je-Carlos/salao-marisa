/* Blocking, same-origin head script applies the authenticated preference before paint. */
(() => {
  const root = document.documentElement;
  const media = window.matchMedia('(prefers-color-scheme: dark)');
  const meta = document.querySelector('meta[name="theme-color"]');
  const apply = () => {
    const preference = root.dataset.themePreference || 'auto';
    const theme = preference === 'auto' ? (media.matches ? 'dark' : 'light') : preference;
    root.dataset.bsTheme = theme;
    if (meta) meta.content = theme === 'dark' ? '#121212' : '#F5F5F5';
    root.dispatchEvent(new CustomEvent('themechange', { detail: { theme } }));
  };
  apply();
  media.addEventListener('change', apply);
})();
