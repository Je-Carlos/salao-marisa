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
  const saleForm = document.querySelector('[data-sale-form]');
  const costPrecision = Number(saleForm?.dataset.costPrecision || 2);
  const money = value => Number(value || 0).toLocaleString('pt-BR', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  const costMoney = value => Number(value || 0).toLocaleString('pt-BR', {
    minimumFractionDigits: costPrecision,
    maximumFractionDigits: costPrecision,
  });
  const formatMoneyInput = input => {
    const raw = input.value.trim();
    if (!raw) return;
    const value = Number(raw);
    if (!Number.isFinite(value)) return;
    input.value = value.toFixed(2);
  };
  document.addEventListener('input', event => {
    const input = event.target;
    if (!(input instanceof HTMLInputElement) || !input.matches('input[data-money]')) return;
    const raw = input.value;
    const decimals = raw.includes('.') ? raw.split('.')[1].length : 0;
    if (decimals > 2) {
      const value = Number(raw);
      if (Number.isFinite(value)) input.value = (Math.round(value * 100) / 100).toFixed(2);
    }
  }, true);
  document.addEventListener('blur', event => {
    const input = event.target;
    if (input instanceof HTMLInputElement && input.matches('input[data-money]')) {
      formatMoneyInput(input);
    }
  }, true);
  const productEntry = value => {
    const entry = productPrices[value];
    if (entry && typeof entry === 'object') return entry;
    return { price: entry || '', cost: '' };
  };
  const lineTotals = row => {
    const quantity = Math.max(0, Number(row.querySelector('.sale-item-quantity')?.value || 0));
    const price = Math.max(0, Number(row.querySelector('.sale-item-price')?.value || 0));
    const type = row.querySelector('.sale-item-discount-type')?.value || '';
    const input = Math.max(0, Number(row.querySelector('.sale-item-discount')?.value || 0));
    const base = quantity * price;
    let discount = 0;
    if (type === 'FIXED') discount = input;
    else if (type === 'PERCENT') discount = base * (input / 100);
    discount = Math.min(Math.max(discount, 0), base);
    return { base, discount, net: base - discount };
  };
  const updateSaleSummary = () => {
    const subtotalOutput = document.querySelector('[data-summary="subtotal"]');
    const itemDiscountOutput = document.querySelector('[data-summary="item-discounts"]');
    const generalDiscountOutput = document.querySelector('[data-summary="general-discount"]');
    const totalOutput = document.querySelector('[data-summary="total"]');
    if (!totalOutput) return;
    let subtotal = 0;
    let itemDiscounts = 0;
    let netAfterItems = 0;
    document.querySelectorAll('[data-sale-item]:not(.is-removed)').forEach(row => {
      const totals = lineTotals(row);
      subtotal += totals.base;
      itemDiscounts += totals.discount;
      netAfterItems += totals.net;
    });
    const generalType = document.querySelector('.general-discount-type');
    const generalInput = document.querySelector('.general-discount-input');
    const generalValue = Math.max(0, Number(generalInput?.value || 0));
    let generalDiscount = 0;
    if (generalType?.value === 'FIXED') generalDiscount = generalValue;
    else if (generalType?.value === 'PERCENT') generalDiscount = netAfterItems * (generalValue / 100);
    generalDiscount = Math.min(Math.max(generalDiscount, 0), netAfterItems);
    if (subtotalOutput) subtotalOutput.textContent = `R$ ${money(subtotal)}`;
    if (itemDiscountOutput) itemDiscountOutput.textContent = `R$ ${money(itemDiscounts)}`;
    if (generalDiscountOutput) generalDiscountOutput.textContent = `R$ ${money(generalDiscount)}`;
    totalOutput.textContent = `R$ ${money(netAfterItems - generalDiscount)}`;
  };
  const updateSaleLine = row => {
    const totals = lineTotals(row);
    const output = row.querySelector('[data-sale-line-total]');
    if (output) output.textContent = `R$ ${money(totals.net)}`;
    const product = row.querySelector('.sale-item-product');
    const costHint = row.querySelector('[data-sale-item-cost]');
    if (costHint && product) {
      const cost = productEntry(product.value).cost;
      costHint.textContent = cost ? `Custo un.: R$ ${costMoney(cost)}` : 'Custo un.: indisponível';
    }
    updateSaleSummary();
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
        price.value = productEntry(product.value).price;
        price.dataset.autofilled = 'true';
      }
      updateSaleLine(row);
    });
    price?.addEventListener('input', () => {
      price.dataset.autofilled = 'false';
      updateSaleLine(row);
    });
    discountType?.addEventListener('change', () => {
      toggleDiscount(discountType, discountInput);
      updateSaleLine(row);
    });
    discountInput?.addEventListener('input', () => updateSaleLine(row));
    row.querySelectorAll('.sale-item-quantity').forEach(input => {
      input.addEventListener('input', () => updateSaleLine(row));
    });
    toggleDiscount(discountType, discountInput);
    updateSaleLine(row);
  };
  const generalType = document.querySelector('.general-discount-type');
  const generalInput = document.querySelector('.general-discount-input');
  generalType?.addEventListener('change', () => {
    toggleDiscount(generalType, generalInput);
    updateSaleSummary();
  });
  generalInput?.addEventListener('input', updateSaleSummary);
  toggleDiscount(generalType, generalInput);
  document.querySelectorAll('[data-sale-item]').forEach(bindSaleLine);
  updateSaleSummary();
  const formsetLines = container =>
    Array.from(container.children).filter(child => child.matches('[data-formset-line]'));
  const refreshFormset = container => {
    const lines = formsetLines(container);
    const visible = lines.filter(line => !line.classList.contains('is-removed'));
    visible.forEach((line, index) => {
      const title = line.querySelector('.formset-legend-title');
      if (title) title.textContent = `Item ${index + 1}`;
    });
    lines.forEach(line => {
      const remove = line.querySelector('[data-remove-line]');
      if (remove) remove.disabled = visible.length <= 1;
    });
  };
  document.addEventListener('click', event => {
    const button = event.target.closest('[data-remove-line]');
    if (!button || button.disabled) return;
    const line = button.closest('[data-formset-line]');
    const container = line?.parentElement;
    if (!line || !container) return;
    const deleteInput = line.querySelector('input[name$="-DELETE"]');
    if (deleteInput) deleteInput.checked = true;
    line.classList.add('is-removed');
    refreshFormset(container);
    if (container.querySelector('[data-sale-item]')) updateSaleSummary();
  });
  const purchaseLines = document.getElementById('purchase-lines');
  const saleLines = document.getElementById('sale-lines');
  if (purchaseLines) refreshFormset(purchaseLines);
  if (saleLines) refreshFormset(saleLines);
  document.getElementById('add-purchase-item')?.addEventListener('click', () => {
    const total = document.getElementById('id_items-TOTAL_FORMS');
    if (Number(total.value) >= 100) return;
    const html = document.getElementById('purchase-empty-line').innerHTML.replaceAll('__prefix__', total.value);
    const lines = document.getElementById('purchase-lines');
    lines.insertAdjacentHTML('beforeend', html);
    refreshFormset(lines);
    total.value = String(Number(total.value) + 1);
  });
  document.getElementById('add-sale-item')?.addEventListener('click', () => {
    const total = document.getElementById('id_items-TOTAL_FORMS');
    if (Number(total.value) >= 100) return;
    const html = document.getElementById('sale-empty-line').innerHTML.replaceAll('__prefix__', total.value);
    const lines = document.getElementById('sale-lines');
    lines.insertAdjacentHTML('beforeend', html);
    const added = lines.lastElementChild;
    const addedDiscount = added.querySelector('.sale-item-discount-type');
    if (addedDiscount) addedDiscount.value = '';
    bindSaleLine(added);
    refreshFormset(lines);
    updateSaleSummary();
    total.value = String(Number(total.value) + 1);
  });
  const bindPaymentLine = line => {
    const method = line.querySelector('select[name$="-payment_method"]');
    const amount = line.querySelector('input[name$="-amount"]');
    const received = line.querySelector('input[name$="-received_amount"]');
    const hint = line.querySelector('[data-troco-hint]');
    if (!method || !amount || !received) return;
    const receivedField = received.closest('.field');
    const update = () => {
      const isCash = method.value === 'CASH';
      if (receivedField) receivedField.hidden = !isCash;
      if (!isCash) {
        received.value = '';
        if (hint) hint.hidden = true;
        return;
      }
      if (!received.value.trim()) {
        if (hint) hint.hidden = true;
        return;
      }
      const change = Number(received.value) - Number(amount.value || 0);
      if (!hint) return;
      hint.hidden = false;
      hint.textContent =
        change < -0.005
          ? 'Valor recebido menor que o valor do pagamento.'
          : `Troco: R$ ${money(Math.max(change, 0))}`;
    };
    method.addEventListener('change', update);
    amount.addEventListener('input', update);
    received.addEventListener('input', update);
    update();
  };
  document.querySelectorAll('[data-payment-line]').forEach(bindPaymentLine);
  document.getElementById('add-sale-payment')?.addEventListener('click', () => {
    const total = document.getElementById('id_payments-TOTAL_FORMS');
    if (Number(total.value) >= 10) return;
    const html = document.getElementById('payment-empty-line').innerHTML.replaceAll('__prefix__', total.value);
    const lines = document.getElementById('payment-lines');
    lines.insertAdjacentHTML('beforeend', html);
    bindPaymentLine(lines.lastElementChild);
    total.value = String(Number(total.value) + 1);
  });
  const paymentsForm = document.querySelector('[data-sale-payments]');
  if (paymentsForm) {
    const saleTotal = Number(paymentsForm.dataset.saleTotal || 0);
    const balance = paymentsForm.querySelector('[data-payment-balance]');
    const updatePaymentBalance = () => {
      if (!balance) return;
      let paid = 0;
      paymentsForm.querySelectorAll('input[id^="id_payments-"][id$="-amount"]').forEach(input => {
        paid += Number(input.value || 0);
      });
      const difference = Math.round((paid - saleTotal) * 100) / 100;
      if (Math.abs(difference) < 0.005) {
        balance.textContent = 'Pagamentos conferem com o total.';
      } else if (difference < 0) {
        balance.textContent = `Faltam R$ ${money(Math.abs(difference))} para o total.`;
      } else {
        balance.textContent = `Excedem R$ ${money(difference)} do total.`;
      }
    };
    paymentsForm.addEventListener('input', updatePaymentBalance);
    paymentsForm.addEventListener('change', updatePaymentBalance);
    updatePaymentBalance();
  }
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
