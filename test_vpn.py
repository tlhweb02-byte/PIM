"""VPN 订阅页测试（离线，不连 flower.yt）：python -m unittest test_vpn。"""
import base64
import unittest
from unittest import mock
from urllib.parse import unquote

from streamlit.testing.v1 import AppTest

from modules import mod_vpn

SECRETS = {"vpn": {"portal": "https://example.com/clientarea.php?action=productdetails&id=7", "links": [
    {"name": "Shadowrocket（小火箭）", "protocol": "SS", "desc": "iOS", "url": "https://sub.example/ss"},
    {"name": "Shadowrocket（小火箭）", "protocol": "Trojan", "url": "https://sub.example/tj"},
    {"name": "Clash", "protocol": "SS", "desc": "FlClash", "url": "https://sub.example/clash?a=1&b=2"},
    {"name": "Clash 兼容订阅", "protocol": "SS", "url": "https://sub.example/clash-old"},
    {"name": "空链接", "url": ""},
]}}


class ConfigTests(unittest.TestCase):
    def test_load_config(self):
        portal, password, links = mod_vpn.load_config(SECRETS)
        self.assertEqual((portal, password), ("https://example.com/clientarea.php?action=productdetails&id=7", ""))
        self.assertEqual(len(links), 4)  # 空链接被跳过
        self.assertEqual(links[1]["desc"], "")

    def test_empty_config(self):
        self.assertEqual(mod_vpn.load_config({}), ("", "", []))

    def test_group_links(self):
        groups = mod_vpn.group_links(mod_vpn.load_config(SECRETS)[2])
        self.assertEqual([g[0] for g in groups], ["Shadowrocket（小火箭）", "Clash", "Clash 兼容订阅"])
        self.assertEqual(groups[0][1], "iOS")
        self.assertEqual([x["protocol"] for x in groups[0][2]], ["SS", "Trojan"])


class ImportUrlTests(unittest.TestCase):
    def test_shadowrocket(self):
        u = mod_vpn.import_url("Shadowrocket（小火箭）", "https://sub.example/ss", "R")
        self.assertTrue(u.startswith("shadowrocket://add/sub://"))
        b64 = u[len("shadowrocket://add/sub://"):].split("?")[0]
        self.assertEqual(base64.b64decode(b64).decode(), "https://sub.example/ss")

    def test_clash_encodes_url(self):
        u = mod_vpn.import_url("Clash", "https://sub.example/clash?a=1&b=2", "R")
        self.assertTrue(u.startswith("clash://install-config?url="))
        self.assertNotIn("&b=2", u)
        self.assertEqual(unquote(u.split("url=")[1].split("&name=")[0]), "https://sub.example/clash?a=1&b=2")

    def test_unsupported(self):
        self.assertEqual(mod_vpn.import_url("Clash 兼容订阅", "https://x"), "")
        self.assertEqual(mod_vpn.import_url("通用订阅", "https://x"), "")

    def test_switch_url(self):
        u = mod_vpn.switch_url("https://flower.yt/clientarea.php?action=productdetails&id=123")
        self.assertEqual(u, "https://flower.yt/clientarea.php?action=productdetails&id=123"
                            "&V2raySocksAction=ActivateSublink&Serviceid=123")
        self.assertEqual(mod_vpn.switch_url("https://flower.yt/clientarea.php"), "")
        self.assertEqual(mod_vpn.switch_url("https://x/?id=abc"), "")
        self.assertEqual(mod_vpn.switch_url(""), "")

    def test_account(self):
        self.assertEqual(mod_vpn.load_account({}), ("", ""))
        self.assertEqual(mod_vpn.load_account({"vpn": {"account": " a@b.c ", "account_password": "p w"}}),
                         ("a@b.c", "p w"))

    def test_masked_box(self):
        h = mod_vpn.copy_box_html("p1", "secret", "密码", mask=True)
        self.assertNotIn(' value="secret"', h)  # 输入框里只显示圆点
        self.assertIn('data-value="secret"', h)  # 复制时取这里
        self.assertIn("密码", h)

    def test_tutorial_images_exist(self):
        for _, img in mod_vpn.TUTORIAL:
            if img:
                self.assertTrue((mod_vpn.ASSETS / "vpn" / img).exists(), img)

    def test_copy_box_escapes(self):
        h = mod_vpn.copy_box_html("b1", 'https://x/?a=1&b="2"')
        self.assertIn('value="https://x/?a=1&amp;b=&quot;2&quot;"', h)
        self.assertIn('getElementById("b1")', h)

    def test_qr(self):
        png = mod_vpn.qr_png("https://sub.example/ss")
        if mod_vpn.qrcode is not None:
            self.assertTrue(png.startswith(b"\x89PNG"))


def _page():
    from modules import mod_vpn as m
    m.render_ui()


class PageTests(unittest.TestCase):
    def _run(self, secrets, account=("", "")):
        # 两个读取函数都打桩，避免读到服务器上真实的 secrets.toml
        with mock.patch.object(mod_vpn, "load_config", return_value=mod_vpn.load_config(secrets)), \
                mock.patch.object(mod_vpn, "load_account", return_value=account):
            return AppTest.from_function(_page).run()

    def test_render(self):
        at = self._run(SECRETS)
        self.assertFalse(at.exception)
        self.assertEqual(at.title[0].value, "VPN 订阅")
        self.assertEqual(self._urls(at), 4)
        labels = [b.proto.label for b in at.get("link_button")]
        self.assertEqual(labels[:2], ["一键打开开关", "进入产品页"])
        self.assertIn("V2raySocksAction=ActivateSublink", at.get("link_button")[0].proto.url)
        steps = sum(1 for h in at.get("html") if '<div class="vpn-tut-step">' in h.proto.body)
        self.assertEqual(steps, len(mod_vpn.TUTORIAL))  # 图文教程每一步都渲染了

    def test_render_with_account(self):
        at = self._run(SECRETS, account=("a@b.c", "pw"))
        self.assertFalse(at.exception)
        self.assertEqual(self._urls(at), 6)  # 4 条订阅 + 账号 + 密码

    @staticmethod
    def _urls(at):
        return sum(1 for h in at.get("html") if 'class="vpn-url"' in h.proto.body)

    def test_password(self):
        secrets = {"vpn": dict(SECRETS["vpn"], password="pw")}
        at = self._run(secrets)
        self.assertEqual(self._urls(at), 0)
        at.text_input[0].input("pw")
        at.button[0].click()
        with mock.patch.object(mod_vpn, "load_config", return_value=mod_vpn.load_config(secrets)), \
                mock.patch.object(mod_vpn, "load_account", return_value=("", "")):
            at.run()
        self.assertEqual(self._urls(at), 4)

    def test_unconfigured(self):
        at = self._run({})
        self.assertEqual(self._urls(at), 0)
        self.assertTrue(at.info)


if __name__ == "__main__":
    unittest.main()
