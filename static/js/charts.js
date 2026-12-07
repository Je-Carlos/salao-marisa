(() => {
  const node = document.getElementById('charts-data');
  if (!node || !window.Chart) return;
  const data = JSON.parse(node.textContent);
  const styles = getComputedStyle(document.documentElement);
  const gold = styles.getPropertyValue('--gold').trim() || '#D4AF37';
  const text = styles.getPropertyValue('--ink').trim() || '#252525';
  const border = styles.getPropertyValue('--line').trim() || '#E4E4E4';
  Chart.defaults.color = text;
  Chart.defaults.borderColor = border;
  const bar = (id, payload, label) => {
    const canvas = document.getElementById(id);
    if (!canvas) return;
    new Chart(canvas, {
      type: 'bar',
      data: {
        labels: payload.labels,
        datasets: [{ label, data: payload.values, backgroundColor: gold, borderRadius: 4 }],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
    });
  };
  const line = (id, payload, label) => {
    const canvas = document.getElementById(id);
    if (!canvas) return;
    new Chart(canvas, {
      type: 'line',
      data: {
        labels: payload.labels,
        datasets: [{ label, data: payload.values, borderColor: gold, backgroundColor: gold, tension: 0.25 }],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
    });
  };
  line('chart-revenue', data.revenue, 'Faturamento');
  line('chart-profit', data.profit, 'Lucro bruto');
  bar('chart-methods', data.methods, 'Modalidade');
  bar('chart-products', data.products, 'Unidades');
  bar('chart-categories', data.categories, 'Unidades');
  bar('chart-product-profit', data.product_profit, 'Lucro bruto');
  bar('chart-stock-category', data.stock_category, 'Valor de custo');
  const flow = document.getElementById('chart-flow');
  if (flow) {
    new Chart(flow, {
      type: 'bar',
      data: {
        labels: data.flow.labels,
        datasets: [
          { label: 'Entradas', data: data.flow.entries, backgroundColor: gold },
          { label: 'Saídas', data: data.flow.exits, backgroundColor: '#7955A1' },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });
  }
})();
