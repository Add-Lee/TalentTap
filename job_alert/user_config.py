import json
import os

_CONFIG_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "scraper_config.json",
)

DEFAULTS: dict = {
    "sites":                ["linkedin", "stepstone"],
    "hours_old":            24,
    "results_per_category": 35,
}


def get() -> dict:
    if os.path.exists(_CONFIG_FILE):
        try:
            with open(_CONFIG_FILE) as f:
                saved = json.load(f)
            return {**DEFAULTS, **saved}
        except Exception:
            pass
    return dict(DEFAULTS)


def save(updates: dict) -> dict:
    current = get()
    current.update(updates)
    with open(_CONFIG_FILE, "w") as f:
        json.dump(current, f, indent=2)
    return current
