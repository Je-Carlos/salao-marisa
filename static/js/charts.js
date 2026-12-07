(() => {
  const node = document.getElementById('charts-data');
  if (!node || !window.Chart) return;

  let data;
  try {
    data = JSON.parse(node.textContent);
    if (typeof data === 'string') data = JSON.parse(data);
  } catch {
    return;
  }
  if (!data || typeof data !== 'object') return;

  const moneyCharts = new Set([
    'chart-revenue',
    'chart-profit',
    'chart-methods',
    'chart-product-profit',
    'chart-stock-category',
  ]);
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const instances = [];
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const number = (value, digits = 0) =>
    Number(value || 0).toLocaleString('pt-BR', {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    });
  const currency = (value) =>
    Number(value || 0).toLocaleString('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    });
  const compact = (value) => {
    const absolute = Math.abs(Number(value || 0));
    if (absolute >= 1000000) return `R$ ${number(Number(value) / 1000000, 1)} mi`;
    if (absolute >= 1000) return `R$ ${number(Number(value) / 1000, 1)} mil`;
    return currency(value);
  };
  const tick = (value, chartId) =>
    moneyCharts.has(chartId) ? compact(value) : number(value);

  const baseOptions = (chartId, showLegend = false) => {
    const text = css('--ink') || '#252525';
    const muted = css('--muted') || '#666666';
    const line = css('--line') || '#E4E4E4';
    const surface = css('--surface') || '#FFFFFF';
    return {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: {
          display: showLegend,
          position: 'bottom',
          align: 'start',
          labels: {
            color: muted,
            boxWidth: 8,
            boxHeight: 8,
            usePointStyle: true,
            pointStyle: 'circle',
            padding: 16,
            font: { size: 11 },
          },
        },
        tooltip: {
          backgroundColor: surface,
          titleColor: text,
          bodyColor: text,
          borderColor: line,
          borderWidth: 1,
          padding: 10,
          displayColors: false,
          callbacks: {
            label: (context) => {
              const value = context.parsed.y ?? context.parsed;
              const prefix = showLegend ? `${context.dataset.label}: ` : '';
              return `${prefix}${tick(value, chartId)}`;
            },
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          border: { display: false },
          ticks: { color: muted, maxRotation: 0, autoSkip: true, font: { size: 11 } },
        },
        y: {
          beginAtZero: true,
          border: { display: false },
          grid: { color: line, drawTicks: false },
          ticks: {
            color: muted,
            maxTicksLimit: 6,
            precision: moneyCharts.has(chartId) ? undefined : 0,
            font: { size: 11 },
            callback: (value) => tick(value, chartId),
          },
        },
      },
    };
  };

  const add = (chart) => {
    if (chart) instances.push(chart);
  };

  const line = (id, series, label) => {
    const canvas = document.getElementById(id);
    if (!canvas || !series || !Array.isArray(series.labels) || !series.labels.length) return;
    const gold = css('--gold-raw') || '#D4AF37';
    add(
      new Chart(canvas, {
        type: 'line',
        data: {
          labels: series.labels,
          datasets: [
            {
              label,
              data: series.values,
              borderColor: gold,
              backgroundColor: gold,
              borderWidth: 2,
              pointRadius: 2.5,
              pointHoverRadius: 4,
              pointBackgroundColor: gold,
              tension: 0.28,
            },
          ],
        },
        options: baseOptions(id),
      })
    );
  };

  const bar = (id, series, label) => {
    const canvas = document.getElementById(id);
    if (!canvas || !series || !Array.isArray(series.labels) || !series.labels.length) return;
    const gold = css('--gold-raw') || '#D4AF37';
    add(
      new Chart(canvas, {
        type: 'bar',
        data: {
          labels: series.labels,
          datasets: [
            {
              label,
              data: series.values,
              backgroundColor: gold,
              borderRadius: 6,
              borderSkipped: false,
              maxBarThickness: 28,
              categoryPercentage: 0.72,
              barPercentage: 0.82,
            },
          ],
        },
        options: baseOptions(id),
      })
    );
  };

  const flow = () => {
    const canvas = document.getElementById('chart-flow');
    if (
      !canvas ||
      !data.flow ||
      !Array.isArray(data.flow.labels) ||
      !data.flow.labels.length
    ) {
      return;
    }
    const gold = css('--gold-raw') || '#D4AF37';
    const neutral = css('--subtle') || '#8A8A8A';
    add(
      new Chart(canvas, {
        type: 'bar',
        data: {
          labels: data.flow.labels,
          datasets: [
            {
              label: 'Entradas',
              data: data.flow.entries,
              backgroundColor: gold,
              borderRadius: 4,
              borderSkipped: false,
              maxBarThickness: 20,
            },
            {
              label: 'Saídas',
              data: data.flow.exits,
              backgroundColor: neutral,
              borderRadius: 4,
              borderSkipped: false,
              maxBarThickness: 20,
            },
          ],
        },
        options: baseOptions('chart-flow', true),
      })
    );
  };

  const build = () => {
    while (instances.length) {
      const chart = instances.pop();
      try {
        chart.destroy();
      } catch {
        /* A destroyed canvas is already gone. */
      }
    }
    Chart.defaults.color = css('--ink') || '#252525';
    Chart.defaults.borderColor = css('--line') || '#E4E4E4';
    Chart.defaults.font.family = 'Inter, system-ui, sans-serif';
    Chart.defaults.font.size = 11;
    line('chart-revenue', data.revenue, 'Faturamento');
    line('chart-profit', data.profit, 'Lucro bruto');
    bar('chart-methods', data.methods, 'Modalidade');
    bar('chart-products', data.products, 'Unidades');
    bar('chart-categories', data.categories, 'Unidades');
    bar('chart-product-profit', data.product_profit, 'Lucro bruto');
    bar('chart-stock-category', data.stock_category, 'Valor de custo');
    flow();
    if (reducedMotion.matches) {
      instances.forEach((chart) => chart.resize());
    }
  };

  build();

  let scheduled = false;
  const rebuild = () => {
    if (scheduled) return;
    scheduled = true;
    window.requestAnimationFrame(() => {
      scheduled = false;
      build();
    });
  };
  new MutationObserver(rebuild).observe(document.documentElement, {
    attributes: true,
    attributeFilter: ['data-bs-theme'],
  });
  reducedMotion.addEventListener('change', rebuild);
})();
