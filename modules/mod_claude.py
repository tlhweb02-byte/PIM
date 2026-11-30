"""Claude 检测页（/Claude），说明见 modules/netcheck.py。"""
from modules import netcheck


def render_ui():
    netcheck.render_app("Claude", "claude", "Claude", ["claude.ai", "api.anthropic.com", "www.anthropic.com"],
                        "https://status.claude.com/api/v2/status.json", "Anthropic")
