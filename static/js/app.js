(() => {
  const icons = () => { if (window.lucide) window.lucide.createIcons(); };
  icons();
  document.querySelectorAll('.sidebar a.nav-link').forEach(link => {
    if (link.pathname === window.location.pathname || (link.pathname !== '/' && window.location.pathname.startsWith(link.pathname))) {
      link.setAttribute('aria-current', 'page');
    }
  });
  const enableForm = form => {
    form.removeAttribute('aria-busy');
    form.querySelectorAll('[data-submit-pending]').forEach(button => {
      button.disabled = false;
      delete button.dataset.submitPending;
    });
  };
  document.addEventListener('submit', event => {
    const form = event.target;
    if (form.dataset.noBusy !== undefined) return;
    if (form.getAttribute('aria-busy') === 'true') { event.preventDefault(); return; }
    form.setAttribute('aria-busy', 'true');
    setTimeout(() => form.querySelectorAll('button[type="submit"]').forEach(button => {
      button.disabled = true;
      button.dataset.submitPending = 'true';
    }), 0);
  });
  document.body.addEventListener('htmx:afterRequest', event => {
    const form = event.detail.elt.closest('form');
    if (form) enableForm(form);
  });
  document.body.addEventListener('htmx:afterSwap', icons);
  document.body.addEventListener('htmx:sendError', () => {
    document.getElementById('connection-status').hidden = false;
  });
  window.addEventListener('pageshow', () => document.querySelectorAll('form[aria-busy]').forEach(enableForm));
})();
