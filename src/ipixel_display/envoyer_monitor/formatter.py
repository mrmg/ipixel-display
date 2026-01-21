import re
from datetime import datetime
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


def _enhance_deployment(depl: Dict[str, Any]) -> Dict[str, Any]:
    data = depl.copy()

    # Preserve the original status string and derive helpers
    original_status = str(depl.get("status", ""))
    status = original_status.lower()
    data["status"] = original_status

    if "deployed" in status or "finished" in status or "successful" in status:
        data["status_color"] = "green"
        data["status_icon"] = "✓"
        data["status_short"] = "OK"
    elif "failed" in status or "error" in status or "cancelled" in status:
        data["status_color"] = "red"
        data["status_icon"] = "✗"
        data["status_short"] = "ERR"
    elif "pending" in status or "queued" in status:
        data["status_color"] = "amber"
        data["status_icon"] = "⏳"
        data["status_short"] = "WAIT"
    elif "deploying" in status or "building" in status or "uploading" in status:
        data["status_color"] = "blue"
        data["status_icon"] = "⟳"
        data["status_short"] = "DEP"
    else:
        data["status_color"] = "white"
        data["status_icon"] = "?"
        data["status_short"] = "UNK"

    commit_obj = depl.get("commit", {}) or {}

    commit_hash = depl.get("commit_hash") or commit_obj.get("short") or ""
    commit_message = depl.get("commit_message") or commit_obj.get("message") or ""
    commit_branch = depl.get("commit_branch") or commit_obj.get("branch") or ""
    deploy_user = depl.get("user", {})
    commit_author = (deploy_user.get("name") if isinstance(deploy_user, dict) else None) or depl.get("commit_author") or commit_obj.get("author") or ""
    
    # Short commit hash
    data["commit_short"] = str(commit_hash)[:7]
    
    # Force commit message to a single line (good for scrolling displays)
    commit_message_single = " ".join(str(commit_message).split())
    data["commit_message_full"] = commit_message_single
    data["commit_message"] = commit_message_single
    
    # Branch and author (author truncated for narrow displays)
    author_full = str(commit_author)
    data["branch"] = str(commit_branch)
    data["commit_author"] = author_full
    data["commit_author_short"] = author_full[:10]
    data["commit_author_full"] = author_full


    created_at = depl.get("created_at", "") or depl.get("updated_at", "")
    if created_at:
        try:
            dt = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
            data["time_ago"] = _time_ago(dt)
            data["time_short"] = dt.strftime("%H:%M")
        except Exception:
            data["time_ago"] = ""
            data["time_short"] = ""
    else:
        data["time_ago"] = ""
        data["time_short"] = ""

    return data



def _time_ago(dt: datetime) -> str:
    from datetime import datetime as now
    diff = (now.now() - dt).total_seconds()

    if diff < 60:
        return f"{int(diff)}s"
    elif diff < 3600:
        return f"{int(diff / 60)}m"
    elif diff < 86400:
        return f"{int(diff / 3600)}h"
    else:
        return f"{int(diff / 86400)}d"


def format_deployment(depl: Dict[str, Any], template: str) -> str:
    enhanced = _enhance_deployment(depl)
    return TemplateFormatter(template).format(enhanced)


def format_deployments(deps: List[Dict[str, Any]], template: str, separator: str = "\n") -> str:
    return separator.join(format_deployment(d, template) for d in deps)


TEMPLATES = {
    "simple": "{{status_short}} - {{commit_short}}",
    "status": "{{status_icon}} {{status}} - {{commit_short}}",
    "commit": "{{commit_short}}: {{commit_message}}",
    "full": "{{status_icon}} {{status}}\n{{commit_short}} - {{commit_message}}\nBranch: {{branch}} ({{time_ago}})",
    "led-3line": "[left]{{commit_branch}} : {{commit_author_short}}[/left]\nStatus: [{{status_color}}]{{status}}[/]\n{{commit_message_full}}",
    "led-colored": "[{{status_color}}]{{status_icon}} {{status}}[/]\n{{commit_short}} - {{time_short}}\n{{commit_message}}",
    "led-legacy": "{{status_short}} [right][{{status_color}}]{{status_icon}}[/][/right]\n{{commit_short}} - {{time_short}}\n{{commit_message}}",
     "ipixel": "{{commit_branch}} / {{commit_short}}: {{commit_author_full}}: {{commit_message}}: {{status}}",
}




def get_predefined_template(name: str) -> Optional[str]:
    return TEMPLATES.get(name)


def load_template_file(path: str) -> str:
    with open(path, 'r') as f:
        return f.read().strip()
