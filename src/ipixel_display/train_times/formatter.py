import re
from typing import Dict, Any, List, Optional

class TemplateFormatter:
    VARIABLE_PATTERN = re.compile(r"\{\{([a-zA-Z0-9_.]+)\}\}")

    def __init__(self, template: str):
        self.template = template

    def format(self, data: Dict[str, Any]) -> str:
        def replace_var(match):
            var_name = match.group(1)
            value = self._get_nested_value(data, var_name)
            return str(value) if value is not None else ""
        return self.VARIABLE_PATTERN.sub(replace_var, self.template)

    def _get_nested_value(self, data: Dict[str, Any], key: str) -> Any:
        keys = key.split('.')
        value: Any = data
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            elif isinstance(value, list):
                try:
                    idx = int(k)
                    value = value[idx] if 0 <= idx < len(value) else None
                except (ValueError, IndexError):
                    value = None
            else:
                value = None
            if value is None:
                break
        return value


def _enhance_departure(dep: Dict[str, Any]) -> Dict[str, Any]:
    data = dep.copy()

    if "calling_at" in dep and isinstance(dep["calling_at"], list):
        data["calling_at_str"] = ", ".join(dep["calling_at"])

    status = str(dep.get("status", "")).lower()
    if "on time" in status:
        data["status_color"] = "green"
    elif "cancelled" in status or "canceled" in status:
        data["status_color"] = "red"
    elif "delayed" in status:
        data["status_color"] = "amber"
    else:
        data["status_color"] = "white"

    status_short = str(dep.get("status_short", "")).lower()
    if "on time" in status_short:
        data["status_short_color"] = "green"
    elif "cancelled" in status_short or "canceled" in status_short:
        data["status_short_color"] = "red"
    elif "exp:" in status_short:
        data["status_short_color"] = "red"
    else:
        data["status_short_color"] = "white"

    if data.get("is_cancelled"):
        data["status_compact"] = "XX"
        data["status_compact_color"] = "red"
    elif data.get("delay_minutes", 0) > 0:
        mins = data.get("delay_minutes", 0)
        data["status_compact"] = f"{mins:02d}"
        data["status_compact_color"] = "red"
    else:
        data["status_compact"] = "OK"
        data["status_compact_color"] = "green"

    dest = data.get("destination", "")
    data["destination_narrow"] = dest.upper()[:10]
    return data


def format_departure(dep: Dict[str, Any], template: str) -> str:
    enhanced = _enhance_departure(dep)
    return TemplateFormatter(template).format(enhanced)


def format_departures(deps: List[Dict[str, Any]], template: str, separator: str = "\n") -> str:
    return separator.join(format_departure(d, template) for d in deps)

# Legacy layouts

def format_legacy_summary(dep: Dict[str, Any]) -> str:
    d = _enhance_departure(dep)
    return (
        f"[left][white]{d.get('std','')}[/][/left] "
        f"[amber]{d.get('destination_narrow','')}[/] "
        f"[right][{d.get('status_compact_color','white')}]" \
        f"{d.get('status_compact','')}[/][/right]"
    )


def format_legacy_duo(deps: List[Dict[str, Any]]) -> str:
    if not deps:
        return ""
    first = format_legacy_summary(deps[0])
    calling = ""
    d1 = _enhance_departure(deps[0])
    if d1.get("calling_at_str"):
        calling = f"[amber]Calling at: {d1['calling_at_str']}[/]"
    second = format_legacy_summary(deps[1]) if len(deps) > 1 else ""
    lines = [first]
    if calling:
        lines.append(calling)
    if second:
        lines.append(second)
    return "\n".join(lines)


def format_legacy_trio(deps: List[Dict[str, Any]]) -> str:
    lines: List[str] = []
    for dep in deps[:3]:
        lines.append(format_legacy_summary(dep))
    return "\n".join(lines)


TEMPLATES = {
    "simple": "{{std}} → {{destination}}",
    "status": "{{std}} → {{destination}} - {{status}}",
    "platform": "{{std}} → {{destination}} - Platform {{platform}}",
    "full": "{{std}} → {{destination}} - {{status}} - Platform {{platform}}",
    "led-3line": "{{std}} → {{destination}}\n{{platform}} - {{status}}\n{{calling_at_str}}",
    "led-colored": "{{std}} → {{destination}}\n[{{status_color}}]{{status}}[/] - Plat {{platform}}\n{{calling_at_str}}",
    "led-legacy": "{{std}}{{destination_narrow}}[right][{{status_compact_color}}]{{status_compact}}[/][/right]\nPlat {{platform}} - {{status}}\n{{calling_at_str}}",
    "led-legacy-duo": "",
    "led-legacy-trio": "",
    "sketchybar": "{{std}}: {{origin_code}} → {{to_code}} ({{status_short}})",
    "sketchybar-long": "{{std}}: {{origin}} → {{destination}} ({{status_short}})",
    "sketchybar-compact": "{{std}}: {{origin_code}} → {{to_code}} ({{status_short}})",
}


def get_predefined_template(name: str) -> Optional[str]:
    return TEMPLATES.get(name)


def load_template_file(path: str) -> str:
    with open(path, 'r') as f:
        return f.read().strip()
