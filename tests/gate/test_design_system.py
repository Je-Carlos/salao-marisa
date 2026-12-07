"""Deterministic design-system gate: tokens, contrast, local assets and shell contracts."""

import json
import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.gate

ROOT = Path(__file__).resolve().parents[2]
CSS = ROOT / "static" / "css"
TEMPLATES = ROOT / "templates"


def read(path):
    return path.read_text(encoding="utf-8")


def parse_vars(text):
    values = {}
    for name, value in re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", text):
        values[name] = value.strip()
    return values


def luminance(color):
    value = color.lstrip("#")
    channels = [int(value[index : index + 2], 16) / 255 for index in (0, 2, 4)]

    def linear(channel):
        return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(channel) for channel in channels)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first, second):
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


LIGHT = parse_vars(read(CSS / "tokens.css"))
DARK_BLOCK = read(CSS / "themes.css").split('[data-bs-theme="dark"]', 1)[1].split("}", 1)[0]
DARK = parse_vars(DARK_BLOCK)


@pytest.mark.parametrize(
    ("palette", "foreground", "background", "minimum"),
    [
        (LIGHT, "--ink", "--page", 4.5),
        (LIGHT, "--muted", "--surface", 4.5),
        (LIGHT, "--gold", "--surface", 4.5),
        (LIGHT, "--primary-text", "--primary", 4.5),
        (LIGHT, "--focus", "--page", 3.0),
        (LIGHT, "--control-border", "--surface", 3.0),
        (LIGHT, "--success", "--success-bg", 4.5),
        (LIGHT, "--warning", "--warning-bg", 4.5),
        (LIGHT, "--danger", "--danger-bg", 4.5),
        (LIGHT, "--info", "--info-bg", 4.5),
        (LIGHT, "--reserve", "--reserve-bg", 4.5),
        (DARK, "--ink", "--page", 4.5),
        (DARK, "--muted", "--surface", 4.5),
        (DARK, "--gold", "--surface", 4.5),
        (DARK, "--primary-text", "--primary", 4.5),
        (DARK, "--focus", "--page", 3.0),
        (DARK, "--control-border", "--surface", 3.0),
        (DARK, "--success", "--success-bg", 4.5),
        (DARK, "--warning", "--warning-bg", 4.5),
        (DARK, "--danger", "--danger-bg", 4.5),
        (DARK, "--info", "--info-bg", 4.5),
        (DARK, "--reserve", "--reserve-bg", 4.5),
    ],
)
def test_approved_palette_meets_contrast(palette, foreground, background, minimum):
    assert palette[foreground].startswith("#")
    assert palette[background].startswith("#")
    assert contrast(palette[foreground], palette[background]) >= minimum


def test_official_tokens_are_preserved():
    assert LIGHT["--page"].lower() == "#f5f5f5"
    assert LIGHT["--surface"].lower() == "#ffffff"
    assert LIGHT["--ink"].lower() == "#252525"
    assert LIGHT["--muted"].lower() == "#666666"
    assert LIGHT["--line"].lower() == "#e4e4e4"
    assert LIGHT["--menu"].lower() == "#141414"
    assert LIGHT["--primary"].lower() == "#141414"
    assert LIGHT["--gold"].lower() == "#806018"
    assert LIGHT["--gold-raw"].lower() == "#d4af37"
    assert DARK["--page"].lower() == "#121212"
    assert DARK["--surface"].lower() == "#1e1e1e"
    assert DARK["--primary"].lower() == "#d4af37"


def test_motion_is_short_and_reduced_motion_is_honored():
    css = read(CSS / "app.css").lower()
    assert "transition: all" not in css
    assert "prefers-reduced-motion" in css
    assert "@keyframes" not in css


def test_local_fonts_and_weights_exist():
    tokens = read(CSS / "tokens.css")
    faced = re.findall(
        r'font-family:\s*([^;]+);\s*src:\s*url\("([^"]+)"\).*?font-weight:\s*(\d+)',
        tokens,
        re.DOTALL,
    )
    assert faced
    for family, url, weight in faced:
        assert (CSS / url).resolve().exists()
        if "Inter" in family:
            assert weight in {"400", "700"}
        if "Playfair" in family:
            assert weight == "600"


def test_logo_is_square_and_keeps_intrinsic_ratio():
    svg = read(ROOT / "static" / "images" / "marisa.svg")
    width = int(re.search(r'width="(\d+)"', svg).group(1))
    height = int(re.search(r'height="(\d+)"', svg).group(1))
    view_box = re.search(r'viewBox="([^"]+)"', svg).group(1).split()
    assert width == height
    assert view_box[2] == view_box[3]
    for name in ("base.html", "layouts/app.html", "layouts/auth.html"):
        template = read(TEMPLATES / name)
        if "marisa.svg" in template and "<img" in template:
            assert 'width="291" height="291"' in template


def test_head_and_shell_contracts():
    base = read(TEMPLATES / "base.html")
    assert 'href="#main-content"' in base
    assert 'name="theme-color"' in base
    assert 'rel="preload"' in base
    assert base.index("tokens.css") < base.index("themes.css") < base.index("app.css")
    assert "http://" not in base and "https://" not in base
    shell = read(TEMPLATES / "layouts/app.html")
    assert 'aria-current="page"' in shell
    assert 'aria-label="Abrir menu"' in shell
    assert "nav_active" in shell
    assert 'role="navigation"' not in shell
    assert shell.count("nav_active ==") >= 10


def test_dashboard_serializes_charts_once_and_exposes_alternatives():
    views = read(ROOT / "apps" / "reports" / "views.py")
    assert '"charts": charts' in views
    assert "json.dumps(charts)" not in views
    dashboard = read(TEMPLATES / "reports" / "dashboard.html")
    assert "charts|json_script" in dashboard
    assert "chart_cards" in dashboard
    card = read(TEMPLATES / "components" / "chart_card.html")
    assert "<details" in card
    assert "<table>" in card
    assert 'role="img"' in card


def test_htmx_and_form_contracts_are_preserved():
    products = read(TEMPLATES / "catalog" / "product_list.html")
    assert "hx-get=\"{% url 'catalog:product_list' %}\"" in products
    assert 'hx-target="#product-results"' in products
    sale = read(TEMPLATES / "sales" / "form.html")
    assert "data-sale-item" in sale
    assert "sale-empty-line" in sale
    assert "payment-empty-line" not in sale
    finalize = read(TEMPLATES / "sales" / "finalize.html")
    assert "payment-lines" in finalize
    assert "review_token" in finalize
    reports = read(TEMPLATES / "reports" / "report.html")
    assert "exportar=csv" in reports and "exportar=xlsx" in reports
    assert "cell.kind" in reports


def test_design_eval_cases_reference_existing_safe_sources():
    cases = json.loads(read(ROOT / "tools" / "evals" / "design.json"))
    assert len(cases) >= 3
    safe = {".py", ".sh", ".yaml", ".yml", ".css", ".js", ".html", ".md", ".json", ".txt"}
    for case in cases:
        assert case["expected"] == "PASS"
        assert case["critical"] is True
        assert case["source_paths"]
        for name in case["source_paths"]:
            source = ROOT / name
            assert source.exists(), name
            assert source.suffix in safe, name


def test_placeholders_and_control_boundaries_meet_contrast():
    assert contrast(LIGHT["--subtle"], LIGHT["--surface"]) >= 4.5
    assert contrast(LIGHT["--control-border"], LIGHT["--page"]) >= 3.0
    assert contrast(DARK["--subtle"], DARK["--surface"]) >= 4.5
    assert contrast(DARK["--control-border"], DARK["--page"]) >= 3.0


def test_keyboard_focus_is_solid_and_reduced_motion_rests():
    css = read(CSS / "app.css").lower()
    assert "outline: none" not in css
    assert ".form-control:focus-visible" in css
    assert "outline: 3px solid var(--focus) !important" in css
    assert "transform: none !important" in css


def test_sidebar_shortcuts_have_current_state_and_dashboard_separates_semantics():
    shell = read(TEMPLATES / "layouts" / "app.html")
    assert "nav_active == 'purchase_new'" in shell
    assert "nav_active == 'sale_new'" in shell
    context = read(ROOT / "apps" / "accounts" / "context_processors.py")
    assert '"purchase_create": "purchase_new"' in context
    dashboard = read(TEMPLATES / "reports" / "dashboard.html")
    summary = dashboard.split('id="summary-title"', 1)[1].split('id="stock-title"', 1)[0]
    stock = dashboard.split('id="stock-title"', 1)[1].split('id="charts-title"', 1)[0]
    assert "Estoque baixo" not in summary
    assert "Sem estoque disponível" not in summary
    assert "Estoque baixo" in stock
    assert "Sem estoque disponível" in stock
    views = read(ROOT / "apps" / "reports" / "views.py")
    assert "Sem estoque para exibir." in views


def test_stock_filter_pushes_url_and_reacts_to_select():
    position = read(TEMPLATES / "inventory" / "position.html")
    assert 'hx-push-url="true"' in position
    assert "change from:select" in position


def test_sidebar_scrolls_in_flow_and_collapses_at_every_width():
    css = read(CSS / "app.css")
    sidebar_block = css.split(".sidebar {", 1)[1].split("}", 1)[0]
    assert "position: relative" in sidebar_block
    assert "position: sticky" not in sidebar_block
    assert 'data-sidebar-collapsed="true"' in css
    assert '[data-sidebar-collapsed="true"] .sidebar' in css
    shell = read(TEMPLATES / "layouts" / "app.html")
    assert "data-sidebar-toggle" in shell
    assert "accounts:sidebar_toggle" in shell
    views = read(ROOT / "apps" / "accounts" / "views.py")
    assert "def toggle_sidebar" in views
    assert "sidebar_collapsed" in views
    assert "url_has_allowed_host_and_scheme" in views


def test_money_display_uses_cost_precision_and_exports_round_to_cents():
    templates = "\n".join(read(path) for path in TEMPLATES.rglob("*.html"))
    assert "floatformat:6" not in templates
    assert "floatformat:cost_precision" in templates
    exports = read(ROOT / "apps" / "reports" / "exports.py")
    assert "#,##0.000000" not in exports
    assert "#,##0.00" in exports


def test_finalize_starts_with_one_payment_and_blank_method():
    views = read(ROOT / "apps" / "sales" / "views.py")
    forms = read(ROOT / "apps" / "sales" / "forms.py")
    assert "FinalizePayments" in views
    assert 'initial=[{"payment_method": "", "amount": sale.net_total}]' in views
    assert "FinalizePayments = formset_factory(" in forms
    assert "extra=0" in forms


def test_sale_form_has_live_summary_cost_hint_and_money_mask():
    form = read(TEMPLATES / "sales" / "form.html")
    finalize = read(TEMPLATES / "sales" / "finalize.html")
    script = read(ROOT / "static" / "js" / "app.js")
    assert "data-sale-form" in form
    assert "data-cost-precision" in form
    assert 'data-summary="total"' in form
    assert "data-sale-item-cost" in form
    assert "data-sale-payments" in finalize
    assert "data-payment-balance" in finalize
    assert "updateSaleSummary" in script
    assert "updatePaymentBalance" in script
    assert "data-money" in script
    views = read(ROOT / "apps" / "sales" / "views.py")
    assert '"cost": str(average_cost)' in views


def test_purchase_and_sale_lines_can_be_removed_safely():
    purchase_forms = read(ROOT / "apps" / "inventory" / "forms.py")
    sale_forms = read(ROOT / "apps" / "sales" / "forms.py")
    assert "extra=0" in purchase_forms
    assert "can_delete=True" in purchase_forms
    assert "can_delete=True" in sale_forms
    purchase = read(TEMPLATES / "inventory" / "purchase_form.html")
    sale = read(TEMPLATES / "sales" / "form.html")
    assert "data-remove-line" in purchase
    assert "data-remove-line" in sale
    fields = read(TEMPLATES / "inventory" / "fields.html")
    assert "field.name == 'DELETE'" in fields
    script = read(ROOT / "static" / "js" / "app.js")
    assert "refreshFormset" in script
    assert "is-removed" in script
    assert 'input[name$="-DELETE"]' in script


def test_cash_change_contract_is_wired():
    model = read(ROOT / "apps" / "sales" / "models.py")
    service = read(ROOT / "apps" / "sales" / "services.py")
    queries = read(ROOT / "apps" / "reports" / "queries.py")
    finalize = read(TEMPLATES / "sales" / "finalize.html")
    detail = read(TEMPLATES / "sales" / "detail.html")
    assert "received_amount" in model
    assert "change_amount" in model
    assert "sale_payment_change_matches" in model
    assert "Valor recebido e troco só se aplicam" in service
    assert '"recebido"' in queries
    assert '"troco"' in queries
    assert 'name$="-received_amount"' not in finalize
    assert "data-troco-hint" in finalize
    assert "recebidos R$" in detail
