(() => {
  const icons = () => { if (window.lucide) window.lucide.createIcons(); };
  icons();
  let scrollScheduled = false;
  const markScrollRegions = () => {
    document.querySelectorAll('.table-responsive').forEach(region => {
      if (region.scrollWidth > region.clientWidth + 1) {
        region.tabIndex = 0;
        region.setAttribute('role', 'region');
        const caption = region.querySelector('caption');
        region.setAttribute(
          'aria-label',
          caption ? `Tabela: ${caption.textContent.trim()}` : 'Tabela com rolagem horizontal'
        );
      } else if (region.dataset.scrollRegion === 'true') {
        region.removeAttribute('tabindex');
        region.removeAttribute('role');
        region.removeAttribute('aria-label');
        delete region.dataset.scrollRegion;
      }
      if (region.hasAttribute('tabindex')) region.dataset.scrollRegion = 'true';
    });
  };
  const scheduleScrollRegions = () => {
    if (scrollScheduled) return;
    scrollScheduled = true;
    window.requestAnimationFrame(() => {
      scrollScheduled = false;
      markScrollRegions();
    });
  };
  markScrollRegions();
  window.addEventListener('resize', scheduleScrollRegions);
  if (document.fonts) document.fonts.ready.then(scheduleScrollRegions);
  const pricesNode = document.getElementById('product-prices');
  const productPrices = pricesNode ? JSON.parse(pricesNode.textContent) : {};
  const money = value => value.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const updateSaleLine = row => {
    const quantity = Number(row.querySelector('.sale-item-quantity')?.value || 0);
    const price = Number(row.querySelector('.sale-item-price')?.value || 0);
    const output = row.querySelector('[data-sale-line-total]');
    if (output) output.textContent = `R$ ${money(quantity * price)}`;
  };
  const toggleDiscount = (type, input) => {
    if (!type || !input) return;
    const enabled = Boolean(type.value) && type.value !== 'NONE';
    input.disabled = !enabled;
    input.placeholder = enabled ? '0,00' : 'Selecione o tipo…';
    if (!enabled) input.value = '';
  };
  const bindSaleLine = row => {
    const product = row.querySelector('.sale-item-product');
    const price = row.querySelector('.sale-item-price');
    const discountType = row.querySelector('.sale-item-discount-type');
    const discountInput = row.querySelector('.sale-item-discount');
    product?.addEventListener('change', () => {
      if (price && (!price.value || price.dataset.autofilled === 'true')) {
        price.value = productPrices[product.value] || '';
        price.dataset.autofilled = 'true';
      }
      updateSaleLine(row);
    });
    price?.addEventListener('input', () => {
      price.dataset.autofilled = 'false';
    });
    discountType?.addEventListener('change', () => toggleDiscount(discountType, discountInput));
    row.querySelectorAll('.sale-item-quantity, .sale-item-price').forEach(input => {
      input.addEventListener('input', () => updateSaleLine(row));
    });
    toggleDiscount(discountType, discountInput);
    updateSaleLine(row);
  };
  const generalType = document.querySelector('.general-discount-type');
  const generalInput = document.querySelector('.general-discount-input');
  generalType?.addEventListener('change', () => toggleDiscount(generalType, generalInput));
  toggleDiscount(generalType, generalInput);
  document.querySelectorAll('[data-sale-item]').forEach(bindSaleLine);
  document.getElementById('add-purchase-item')?.addEventListener('click', () => {
    const total = document.getElementById('id_items-TOTAL_FORMS');
    if (Number(total.value) >= 100) return;
    const html = document.getElementById('purchase-empty-line').innerHTML.replaceAll('__prefix__', total.value);
    document.getElementById('purchase-lines').insertAdjacentHTML('beforeend', html);
    total.value = String(Number(total.value) + 1);
  });
  document.getElementById('add-sale-item')?.addEventListener('click', () => {
    const total = document.getElementById('id_items-TOTAL_FORMS');
    if (Number(total.value) >= 100) return;
    const html = document.getElementById('sale-empty-line').innerHTML.replaceAll('__prefix__', total.value);
    const lines = document.getElementById('sale-lines');
    lines.insertAdjacentHTML('beforeend', html);
    const added = lines.lastElementChild;
    added.querySelector('legend').textContent = `Item ${Number(total.value) + 1}`;
    const addedDiscount = added.querySelector('.sale-item-discount-type');
    if (addedDiscount) addedDiscount.value = '';
    bindSaleLine(added);
    total.value = String(Number(total.value) + 1);
  });
  document.getElementById('add-sale-payment')?.addEventListener('click', () => {
    const total = document.getElementById('id_payments-TOTAL_FORMS');
    if (Number(total.value) >= 10) return;
    const html = document.getElementById('payment-empty-line').innerHTML.replaceAll('__prefix__', total.value);
    document.getElementById('payment-lines').insertAdjacentHTML('beforeend', html);
    total.value = String(Number(total.value) + 1);
  });
  document.querySelectorAll('[data-add-formset-line]').forEach(button => {
    button.addEventListener('click', () => {
      const prefix = button.dataset.prefix;
      const total = document.getElementById(`id_${prefix}-TOTAL_FORMS`);
      const template = document.getElementById(button.dataset.template);
      const target = document.getElementById(button.dataset.target);
      if (!total || !template || !target) return;
      if (Number(total.value) >= Number(button.dataset.max || 10)) return;
      const html = template.innerHTML.replaceAll('__prefix__', total.value);
      target.insertAdjacentHTML('beforeend', html);
      total.value = String(Number(total.value) + 1);
    });
  });
  document.querySelectorAll('[data-period-form]').forEach(form => {
    const period = form.querySelector('select[name="periodo"]');
    if (!period) return;
    form.querySelectorAll('input[type="date"]').forEach(input => {
      input.addEventListener('change', () => {
        if (!period.disabled) period.value = 'custom';
      });
    });
  });
  document.querySelectorAll('[data-sidebar-toggle]').forEach(form => {
    form.addEventListener('submit', async event => {
      if (!window.fetch) return;
      event.preventDefault();
      const button = form.querySelector('button');
      button.disabled = true;
      try {
        const response = await fetch(form.action, {
          method: 'POST',
          body: new FormData(form),
          headers: { 'X-Requested-With': 'XMLHttpRequest' },
          credentials: 'same-origin',
        });
        if (!response.ok) throw new Error('sidebar toggle failed');
        const data = await response.json();
        const collapsed = Boolean(data.collapsed);
        document.documentElement.dataset.sidebarCollapsed = collapsed ? 'true' : 'false';
        button.setAttribute('aria-label', collapsed ? 'Expandir menu' : 'Recolher menu');
        button.setAttribute('aria-pressed', collapsed ? 'true' : 'false');
        const label = form.querySelector('.sidebar-collapse-label');
        if (label) label.textContent = collapsed ? 'Expandir' : 'Recolher';
      } catch {
        button.disabled = false;
        form.submit();
        return;
      } finally {
        button.disabled = false;
      }
    });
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
    const element = event.detail.elt;
    const form = element instanceof Element ? element.closest('form') : null;
    if (form) enableForm(form);
  });
  document.body.addEventListener('htmx:afterSwap', () => {
    icons();
    scheduleScrollRegions();
  });
  document.body.addEventListener('htmx:sendError', () => {
    document.getElementById('connection-status').hidden = false;
  });
  window.addEventListener('pageshow', () => document.querySelectorAll('form[aria-busy]').forEach(enableForm));
})();
