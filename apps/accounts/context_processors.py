DEFAULT_PREFERENCES = {"theme": "auto", "density": "comfortable", "sidebar_collapsed": False}


def preferences(request):
    saved = request.user.preferences if request.user.is_authenticated else {}
    clean = dict(DEFAULT_PREFERENCES)
    if isinstance(saved, dict):
        if saved.get("theme") in ("auto", "light", "dark"):
            clean["theme"] = saved["theme"]
        if saved.get("density") in ("comfortable", "compact"):
            clean["density"] = saved["density"]
        clean["sidebar_collapsed"] = saved.get("sidebar_collapsed") is True
    return {"visual_preferences": clean}
