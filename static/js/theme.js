/* Blocking, same-origin head script applies the authenticated preference before paint. */
(() => {
  const root = document.documentElement;
  const media = window.matchMedia('(prefers-color-scheme: dark)');
  const apply = () => {
    const preference = root.dataset.themePreference || 'auto';
    root.dataset.bsTheme = preference === 'auto' ? (media.matches ? 'dark' : 'light') : preference;
  };
  apply();
  media.addEventListener('change', apply);
})();
