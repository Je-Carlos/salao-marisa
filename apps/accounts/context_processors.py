DEFAULT_PREFERENCES = {
    "theme": "auto",
    "density": "comfortable",
    "sidebar_collapsed": False,
    "cost_display": "rounded",
}

NAV_LABELS = {
    "dashboard": "Visão geral",
    "products": "Produtos",
    "categories": "Categorias",
    "suppliers": "Fornecedores",
    "position": "Posição de estoque",
    "purchases": "Compras",
    "purchase_new": "Nova compra",
    "stock_out": "Saídas",
    "adjust": "Ajustes",
    "movements": "Movimentações",
    "replenishment": "Reposição",
    "inventories": "Inventários",
    "sale_new": "Nova venda",
    "drafts": "Rascunhos",
    "sales": "Histórico de vendas",
    "reports": "Relatórios",
    "preferences": "Aparência",
}

SALES_NEW = {"create", "edit", "finalize", "discard"}
CATALOG_PRODUCTS = {
    "product_list",
    "product_create",
    "product_detail",
    "product_update",
    "product_status",
    "product_delete",
}
INVENTORY_KEYS = {
    "position": "position",
    "initial": "position",
    "purchase_list": "purchases",
    "purchase_create": "purchase_new",
    "purchase_detail": "purchases",
    "stock_out": "stock_out",
    "adjust": "adjust",
    "movement_list": "movements",
    "movement_detail": "movements",
    "correction": "movements",
    "replenishment": "replenishment",
    "inventory_list": "inventories",
    "inventory_start": "inventories",
    "inventory_detail": "inventories",
    "inventory_count": "inventories",
    "inventory_confirm": "inventories",
    "inventory_cancel": "inventories",
}


def active_navigation(request):
    """Return the single sidebar key and label for the current route."""
    match = getattr(request, "resolver_match", None)
    if match is None:
        return "", ""
    app = match.app_name or ""
    name = match.url_name or ""
    key = ""
    if app == "reports":
        key = "dashboard" if name == "dashboard" else "reports"
    elif app == "catalog":
        if name in CATALOG_PRODUCTS:
            key = "products"
        elif name.startswith("category"):
            key = "categories"
        elif name.startswith("supplier"):
            key = "suppliers"
    elif app == "inventory":
        key = INVENTORY_KEYS.get(name, "")
    elif app == "sales":
        if name in SALES_NEW:
            key = "sale_new"
        elif name == "drafts":
            key = "drafts"
        elif name:
            key = "sales"
    elif app == "accounts" and name == "preferences":
        key = "preferences"
    return key, NAV_LABELS.get(key, "")


def preferences(request):
    saved = request.user.preferences if request.user.is_authenticated else {}
    clean = dict(DEFAULT_PREFERENCES)
    if isinstance(saved, dict):
        if saved.get("theme") in ("auto", "light", "dark"):
            clean["theme"] = saved["theme"]
        if saved.get("density") in ("comfortable", "compact"):
            clean["density"] = saved["density"]
        if saved.get("cost_display") in ("rounded", "full"):
            clean["cost_display"] = saved["cost_display"]
        clean["sidebar_collapsed"] = saved.get("sidebar_collapsed") is True
    nav_active, nav_active_label = active_navigation(request)
    return {
        "visual_preferences": clean,
        "cost_precision": 6 if clean["cost_display"] == "full" else 2,
        "nav_active": nav_active,
        "nav_active_label": nav_active_label,
    }
