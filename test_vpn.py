"""VPN 订阅页测试（离线，不连 flower.yt）：python -m unittest test_vpn。"""
import base64
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import unquote

from streamlit.testing.v1 import AppTest

from modules import mod_vpn, vpn_split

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
    def setUp(self):
        # 合租数据换成临时文件，不读写线上 data/vpn_split.json
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name) / "vpn_split.json"
        patcher = mock.patch.object(vpn_split, "DATA", self.data)
        patcher.start()
        self.addCleanup(patcher.stop)
        key = mock.patch.object(mod_vpn, "KEY_PATH", Path(tmp.name) / "vpn_cookie.key")
        key.start()
        self.addCleanup(key.stop)
        mod_vpn._fails.clear()

    def _patches(self, secrets, account=("", "")):
        # 两个读取函数都打桩，避免读到服务器上真实的 secrets.toml
        return (mock.patch.object(mod_vpn, "load_config", return_value=mod_vpn.load_config(secrets)),
                mock.patch.object(mod_vpn, "load_account", return_value=account))

    def _run(self, secrets, account=("", ""), tab=None, at=None):
        p1, p2 = self._patches(secrets, account)
        with p1, p2:
            if at is None:
                at = AppTest.from_function(_page)
                if tab:
                    at.query_params["tab"] = tab
            return at.run()

    @staticmethod
    def _urls(at):
        return sum(1 for h in at.get("html") if 'class="vpn-url"' in h.proto.body)

    @staticmethod
    def _html(at):
        return " ".join(h.proto.body for h in at.get("html"))

    def _nav_selected(self, at):
        return [b.key for b in at.button if b.key and b.key.startswith("vpn-nav-") and b.proto.type == "primary"]

    # ---- 01 订阅开关（默认） ----
    def test_default_tab_is_switch(self):
        at = self._run(SECRETS)
        self.assertFalse(at.exception)
        self.assertEqual(at.title[0].value, "VPN 订阅")
        self.assertEqual(self._nav_selected(at), ["vpn-nav-switch"])
        labels = [b.proto.label for b in at.get("link_button")]
        self.assertEqual(labels[:2], ["一键打开开关", "进入产品页"])
        self.assertIn("V2raySocksAction=ActivateSublink", at.get("link_button")[0].proto.url)
        steps = sum(1 for h in at.get("html") if '<div class="vpn-tut-step">' in h.proto.body)
        self.assertEqual(steps, len(mod_vpn.TUTORIAL))  # 图文教程每一步都渲染了
        self.assertEqual(self._urls(at), 0)  # 订阅链接不在这一部分
        self.assertNotIn("<div class=\"vpn-chips\">", self._html(at))  # 合租分摊也不在

    def test_switch_with_account(self):
        at = self._run(SECRETS, account=("a@b.c", "pw"))
        self.assertFalse(at.exception)
        self.assertEqual(self._urls(at), 2)  # 账号 + 密码

    # ---- 02 订阅链接 ----
    def test_links_tab(self):
        at = self._run(SECRETS, tab="links")
        self.assertFalse(at.exception)
        self.assertEqual(self._nav_selected(at), ["vpn-nav-links"])
        self.assertEqual(self._urls(at), 4)
        self.assertEqual(len(at.get("link_button")), 3)  # 两条小火箭 + 一条 Clash 的一键导入

    # ---- 导航 ----
    def test_nav_click_switches_tab(self):
        at = self._run(SECRETS)
        next(b for b in at.button if b.key == "vpn-nav-split").click()
        at = self._run(SECRETS, at=at)
        self.assertFalse(at.exception)
        self.assertEqual(self._nav_selected(at), ["vpn-nav-split"])
        self.assertIn("<div class=\"vpn-chips\">", self._html(at))
        self.assertEqual(at.query_params["tab"], ["split"])

    def test_unknown_tab_falls_back(self):
        at = self._run(SECRETS, tab="oops")
        self.assertFalse(at.exception)
        self.assertEqual(self._nav_selected(at), ["vpn-nav-switch"])

    # ---- 03 合租分摊 ----
    def test_split_section_and_save(self):
        at = self._run(SECRETS, tab="split")
        self.assertFalse(at.exception)
        self.assertTrue(any("vpn-chips" in h.proto.body and "365" in h.proto.body
                            for h in at.get("html")))  # 默认 2026-11-24～2027-11-24
        self.assertFalse(self.data.exists())
        next(b for b in at.button if b.label == "保存并计算").click()
        at = self._run(SECRETS, at=at)
        self.assertFalse(at.exception)
        saved = vpn_split.load(self.data)
        self.assertEqual((saved["rev"], saved["total"], len(saved["members"])), (1, "458.64", 6))

    def test_split_with_joiners(self):
        vpn_split.save({"total": "458.64", "start": "2026-11-24", "end": "2027-11-24",
                        "members": ["我", "甲"], "joiners": [{"name": "乙", "date": "2027-03-01"}]}, self.data)
        at = self._run(SECRETS, tab="split")
        self.assertFalse(at.exception)
        self.assertIn("乙", self._html(at))
        self.assertIn("vpn-notice", self._html(at))

    # ---- 口令 / 未配置 ----
    def test_password(self):
        secrets = {"vpn": dict(SECRETS["vpn"], password="pw")}
        at = self._run(secrets, tab="links")
        self.assertEqual(self._urls(at), 0)
        self.assertFalse([b for b in at.button if (b.key or "").startswith("vpn-nav-")])  # 解锁前不显示导航
        at.text_input[0].input("pw")
        at.button[0].click()
        at = self._run(secrets, at=at)
        self.assertEqual(self._urls(at), 4)
        self.assertIn("pim_vpn=", self._html(at))  # 写入 30 天 Cookie

    def test_wrong_password_then_lock(self):
        secrets = {"vpn": dict(SECRETS["vpn"], password="pw")}
        at = self._run(secrets, tab="links")
        for _ in range(mod_vpn.MAX_FAILS):
            at.text_input[0].input("bad")
            at.button[0].click()
            at = self._run(secrets, at=at)
            self.assertEqual(at.error[0].value, "口令不正确")
        at.text_input[0].input("pw")  # 锁定后口令正确也进不去
        at.button[0].click()
        at = self._run(secrets, at=at)
        self.assertIn("次数过多", at.error[0].value)
        self.assertEqual(self._urls(at), 0)

    def test_saved_cookie_skips_password(self):
        secrets = {"vpn": dict(SECRETS["vpn"], password="pw")}
        with mock.patch.object(mod_vpn, "_saved_token", return_value=mod_vpn.make_token("pw")):
            self.assertEqual(self._urls(self._run(secrets, tab="links")), 4)
        with mock.patch.object(mod_vpn, "_saved_token", return_value=mod_vpn.make_token("old")):
            self.assertEqual(self._urls(self._run(secrets, tab="links")), 0)  # 口令改过，旧 Cookie 失效

    def test_token(self):
        t = mod_vpn.make_token("pw", now=1000)
        self.assertTrue(mod_vpn.check_token(t, "pw", now=1000 + 30 * 86400 - 1))
        self.assertFalse(mod_vpn.check_token(t, "pw", now=1000 + 30 * 86400))  # 过期
        self.assertFalse(mod_vpn.check_token(t, "pw2", now=1000))
        exp, sig = t.split(".")
        self.assertFalse(mod_vpn.check_token(f"{int(exp) + 999}.{sig}", "pw", now=1000))  # 篡改有效期
        for bad in (None, "", "abc", "1.2.3", "x.y", "1.é"):
            self.assertFalse(mod_vpn.check_token(bad, "pw", now=0))
        self.assertEqual(mod_vpn.KEY_PATH.stat().st_mode & 0o777, 0o600)

    def test_lock_is_per_ip_and_expires(self):
        for _ in range(mod_vpn.MAX_FAILS):
            mod_vpn.try_password("bad", "pw", "1.1.1.1", now=100)
        self.assertIn("次数过多", mod_vpn.try_password("pw", "pw", "1.1.1.1", now=101))
        self.assertEqual(mod_vpn.try_password("pw", "pw", "2.2.2.2", now=101), "")
        self.assertEqual(mod_vpn.try_password("pw", "pw", "1.1.1.1", now=101 + mod_vpn.LOCK_SECONDS), "")

    def test_public_only_with_password(self):
        for pw, want in (("pw", True), ("", False)):
            cfg = mod_vpn.load_config({"vpn": dict(SECRETS["vpn"], password=pw)})
            with mock.patch.object(mod_vpn, "load_config", return_value=cfg):
                self.assertEqual(mod_vpn.is_public(), want)

    def test_unconfigured(self):
        at = self._run({})
        self.assertEqual(self._urls(at), 0)
        self.assertTrue(at.info)


if __name__ == "__main__":
    unittest.main()
