"""ChatGPT 检测页（/gpt），说明见 modules/netcheck.py。"""
from modules import netcheck


def render_ui():
    netcheck.render_app("ChatGPT", "gpt", "gpt", ["chatgpt.com", "auth.openai.com", "api.openai.com", "sora.chatgpt.com"],
                        "https://status.openai.com/api/v2/status.json", "OpenAI",
                        extra="ChatGPT 先看地区是否受支持；出口 IP 风险高或很多人共用时，更容易遇到验证和限制。")
