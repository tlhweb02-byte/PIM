"""设备开关页测试（接口全部打桩，不会真的开关机）：python -m unittest test_pc。"""
import unittest
from unittest import mock

import requests
from streamlit.testing.v1 import AppTest

from modules import mod_pc

SECRETS = {"pc": {"token": "TOKEN", "devices": [
    {"name": "16G 老电脑", "id": "DEV1", "desc": "16GB 内存"},
    {"name": "电脑 2", "id": ""},
    {"name": "电脑 3", "id": "DEV3", "token": "OTHER"},
    {"name": "电脑 4"},
]}}


class _Resp:
    def __init__(self, status=200, text="", body=None):
        self.status_code, self.text, self._body = status, text, body

    def json(self):
        if self._body is None:
            raise ValueError
        return self._body


class ConfigTests(unittest.TestCase):
    def test_load_config(self):
        token, password, devices = mod_pc.load_config(SECRETS)
        self.assertEqual((token, password), ("TOKEN", ""))
        self.assertEqual([d["name"] for d in devices], ["16G 老电脑", "电脑 2", "电脑 3", "电脑 4"])
        self.assertEqual([d["token"] for d in devices], ["TOKEN", "TOKEN", "OTHER", "TOKEN"])
        self.assertEqual(devices[3]["id"], "")

    def test_empty_config(self):
        self.assertEqual(mod_pc.load_config({}), ("", "", []))


class SetStateTests(unittest.TestCase):
    def test_request_shape(self):
        s = mock.Mock()
        s.post.return_value = _Resp(200, '{"code":0,"msg":"ok"}', {"code": 0, "msg": "ok"})
        self.assertEqual(mod_pc.set_state("T", "D", "on", session=s), (True, "ok"))
        s.post.assert_called_once_with(
            "https://pt.feiyangkeji.com/api/device/setstate/T/D", data={"state": "on"}, timeout=mod_pc.API_TIMEOUT)

    def test_failures(self):
        s = mock.Mock()
        s.post.return_value = _Resp(200, "", {"code": 401, "msg": "设备离线"})
        self.assertEqual(mod_pc.set_state("T", "D", "off", session=s), (False, "设备离线"))
        s.post.return_value = _Resp(500, "")
        self.assertEqual(mod_pc.set_state("T", "D", "off", session=s), (False, "HTTP 500"))
        s.post.side_effect = requests.Timeout()
        self.assertFalse(mod_pc.set_state("T", "D", "off", session=s)[0])
        self.assertFalse(mod_pc.set_state("T", "", "on")[0])
        self.assertFalse(mod_pc.set_state("T", "D", "reboot")[0])

    def test_retry_on_connect_error(self):
        s, sleep = mock.Mock(), mock.Mock()
        s.post.side_effect = [requests.ConnectTimeout(), requests.ConnectionError(),
                              _Resp(200, "", {"code": 0, "msg": "推送成功"})]
        self.assertEqual(mod_pc.set_state("T", "D", "off", session=s, sleep=sleep), (True, "推送成功"))
        self.assertEqual(s.post.call_count, 3)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [1, 2])

    def test_retry_gives_up(self):
        s, sleep = mock.Mock(), mock.Mock()
        s.post.side_effect = requests.ConnectTimeout()
        ok, msg = mod_pc.set_state("T", "D", "off", session=s, sleep=sleep)
        self.assertFalse(ok)
        self.assertIn("ConnectTimeout", msg)
        self.assertEqual(s.post.call_count, mod_pc.API_ATTEMPTS)

    def test_read_timeout_not_retried(self):
        s, sleep = mock.Mock(), mock.Mock()
        s.post.side_effect = requests.ReadTimeout()
        ok, msg = mod_pc.set_state("T", "D", "off", session=s, sleep=sleep)
        self.assertFalse(ok)
        self.assertIn("可能已送达", msg)
        self.assertEqual(s.post.call_count, 1)
        sleep.assert_not_called()

    def test_plain_text_ok(self):
        s = mock.Mock()
        s.post.return_value = _Resp(200, "success")
        self.assertEqual(mod_pc.set_state("T", "D", "on", session=s), (True, "success"))


NAS = {"host": "10.0.0.9", "user": "u", "password": "p", "command": "wake"}


class _FakeSSH:
    """模拟 paramiko.SSHClient。"""
    def __init__(self, out=b"ok\n", code=0, fail=None):
        self.out, self.code, self.fail, self.closed, self.cmd = out, code, fail, False, None

    def set_missing_host_key_policy(self, _):
        pass

    def connect(self, host, **kw):
        if self.fail:
            raise self.fail
        self.host, self.kw = host, kw

    def exec_command(self, cmd, timeout=None):
        self.cmd = cmd
        stdout = mock.Mock()
        stdout.read.return_value = self.out
        stdout.channel.recv_exit_status.return_value = self.code
        stderr = mock.Mock()
        stderr.read.return_value = b""
        return None, stdout, stderr

    def close(self):
        self.closed = True


class NasTests(unittest.TestCase):
    def test_config(self):
        _, _, devices = mod_pc.load_config({"pc": {"devices": [{"name": "电脑 3", "nas": NAS}]}})
        d = devices[0]
        self.assertEqual(d["nas"]["port"], 22)
        self.assertTrue(mod_pc.device_ready(d))
        self.assertEqual(mod_pc.device_key(d), "nas:10.0.0.9")

    def test_wake(self):
        c = _FakeSSH(b"line1\nWOL sent\n")
        self.assertEqual(mod_pc.wake_via_nas(mod_pc.load_config(
            {"pc": {"devices": [{"nas": NAS}]}})[2][0]["nas"], client_factory=lambda: c), (True, "WOL sent"))
        self.assertEqual((c.host, c.kw["username"], c.kw["port"], c.cmd), ("10.0.0.9", "u", 22, "wake"))
        self.assertTrue(c.closed)

    def test_wake_failures(self):
        nas = {**NAS, "port": 22}
        self.assertEqual(mod_pc.wake_via_nas(nas, client_factory=lambda: _FakeSSH(b"", code=2)), (False, "退出码 2"))
        c, n, sleep = _FakeSSH(fail=TimeoutError()), [], mock.Mock()
        ok, msg = mod_pc.wake_via_nas(nas, client_factory=lambda: n.append(1) or c, sleep=sleep)
        self.assertFalse(ok)
        self.assertIn("TimeoutError", msg)
        self.assertEqual(len(n), mod_pc.NAS_ATTEMPTS)
        self.assertTrue(c.closed)

    def test_wake_retries_connect(self):
        bad, good, sleep = _FakeSSH(fail=TimeoutError()), _FakeSSH(b"sent\n"), mock.Mock()
        factory = mock.Mock(side_effect=[bad, bad, good])
        self.assertEqual(mod_pc.wake_via_nas({**NAS, "port": 22}, client_factory=factory, sleep=sleep), (True, "sent"))
        self.assertEqual(sleep.call_count, 2)
        self.assertTrue(bad.closed and good.closed)

    def test_wake_auth_errors(self):
        """密码错误只试一次；认证阶段超时会重试。"""
        err = mod_pc.paramiko.AuthenticationException
        factory = mock.Mock(return_value=_FakeSSH(fail=err("Authentication failed.")))
        self.assertFalse(mod_pc.wake_via_nas({**NAS, "port": 22}, client_factory=factory, sleep=mock.Mock())[0])
        self.assertEqual(factory.call_count, 1)
        factory = mock.Mock(side_effect=[_FakeSSH(fail=err("Authentication timeout.")), _FakeSSH()])
        self.assertTrue(mod_pc.wake_via_nas({**NAS, "port": 22}, client_factory=factory, sleep=mock.Mock())[0])

    def test_wake_not_resent_after_command(self):
        """命令发出后出错不重发，提示可能已送达。"""
        c = _FakeSSH()
        c.exec_command = mock.Mock(side_effect=TimeoutError())
        factory = mock.Mock(return_value=c)
        ok, msg = mod_pc.wake_via_nas({**NAS, "port": 22}, client_factory=factory, sleep=mock.Mock())
        self.assertFalse(ok)
        self.assertIn("可能已送达", msg)
        self.assertEqual(factory.call_count, 1)
        self.assertTrue(c.closed)


HA = {"url": "http://ha:8123/", "token": "HT", "entity": "switch.pc"}


class HaTests(unittest.TestCase):
    def test_config(self):
        _, _, devices = mod_pc.load_config({"pc": {"devices": [{"name": "电脑 4", "ha": HA}]}})
        d = devices[0]
        self.assertEqual(d["ha"]["url"], "http://ha:8123")
        self.assertTrue(mod_pc.device_ready(d))
        self.assertEqual(mod_pc.device_key(d), "ha:switch.pc")
        self.assertFalse(mod_pc.device_ready({"id": "", "token": "", "ha": {**d["ha"], "token": ""}}))

    def test_set(self):
        ha = {**HA, "url": "http://ha:8123"}
        s = mock.Mock()
        s.post.return_value = _Resp(200, "[]", [])
        self.assertEqual(mod_pc.ha_set(ha, "off", session=s), (True, "已发送"))
        s.post.assert_called_once_with(
            "http://ha:8123/api/services/switch/turn_off",
            headers={"Authorization": "Bearer HT", "Content-Type": "application/json"},
            json={"entity_id": "switch.pc"}, timeout=15)
        s.post.return_value = _Resp(401, "")
        self.assertEqual(mod_pc.ha_set(ha, "on", session=s), (False, "Home Assistant 令牌无效"))
        s.post.side_effect = requests.ConnectionError()
        self.assertFalse(mod_pc.ha_set(ha, "on", session=s)[0])

    def test_status_is_non_blocking(self):
        """HA 很慢时页面不等待：先返回 LOADING，后台查到后返回实际状态。"""
        import time
        mod_pc._ha_poller.clear()

        def slow(_session, url, token, entity):
            time.sleep(0.5)
            return "on"

        with mock.patch.object(mod_pc, "_ha_fetch", side_effect=slow):
            t = time.time()
            self.assertEqual(mod_pc.ha_status("http://ha", "T", "switch.pc"), mod_pc.LOADING)
            self.assertLess(time.time() - t, 0.2)
            for _ in range(40):
                if mod_pc.ha_status("http://ha", "T", "switch.pc") == "on":
                    break
                time.sleep(0.05)
            self.assertEqual(mod_pc.ha_status("http://ha", "T", "switch.pc"), "on")
        mod_pc._ha_poller.clear()


def _app(secrets):
    app = AppTest.from_string("from modules.mod_pc import render_ui\nrender_ui()")
    for k, v in secrets.items():
        app.secrets[k] = v
    return app


class PageTests(unittest.TestCase):
    def setUp(self):
        mod_pc._history.clear()

    def test_cards_and_power_on(self):
        with mock.patch.object(mod_pc, "set_state", return_value=(True, "ok")) as m:
            app = _app(SECRETS).run(timeout=30)
            self.assertEqual(len(app.exception), 0)
            self.assertEqual(app.title[0].value, "电脑开关")
            self.assertEqual([h.value for h in app.subheader], ["16G 老电脑", "电脑 2", "电脑 3", "电脑 4"])
            # 未配置编号的设备按钮不可用
            self.assertFalse(app.button(key="pc-on-0").disabled)
            self.assertTrue(app.button(key="pc-on-1").disabled)
            app.button(key="pc-on-0").click().run(timeout=30)
            m.assert_called_once_with("TOKEN", "DEV1", "on")
            app.button(key="pc-off-2").click().run(timeout=30)
            m.assert_called_with("OTHER", "DEV3", "off")
            self.assertEqual(len(app.exception), 0)

    def test_password_gate(self):
        secrets = {"pc": {**SECRETS["pc"], "password": "1234"}}
        app = _app(secrets).run(timeout=30)
        self.assertEqual(len(app.subheader), 0)
        app.text_input[0].input("wrong")
        app.button[0].click().run(timeout=30)
        self.assertEqual(len(app.subheader), 0)
        self.assertEqual(app.error[0].value, "口令不正确")
        app.text_input[0].input("1234")
        app.button[0].click().run(timeout=30)
        self.assertEqual(len(app.subheader), 4)

    def test_nas_device(self):
        secrets = {"pc": {"token": "TOKEN", "devices": [{"name": "电脑 3", "nas": NAS}]}}
        with mock.patch.object(mod_pc, "wake_via_nas", return_value=(True, "sent")) as w, \
                mock.patch.object(mod_pc, "set_state") as s:
            app = _app(secrets).run(timeout=30)
            self.assertEqual(len(app.exception), 0)
            self.assertFalse(app.button(key="pc-on-0").disabled)
            self.assertTrue(app.button(key="pc-off-0").disabled)
            app.button(key="pc-on-0").click().run(timeout=30)
            w.assert_called_once()
            self.assertEqual(w.call_args.args[0]["host"], "10.0.0.9")
            s.assert_not_called()
            self.assertEqual(len(app.exception), 0)

    def test_ha_device(self):
        secrets = {"pc": {"devices": [{"name": "电脑 4", "ha": HA}]}}
        with mock.patch.object(mod_pc, "ha_set", return_value=(True, "已发送")) as hs, \
                mock.patch.object(mod_pc, "ha_status", return_value="off") as st_:
            app = _app(secrets).run(timeout=30)
            self.assertEqual(len(app.exception), 0)
            self.assertTrue(any("当前已关机" in h.proto.body for h in app.get("html")))
            app.button(key="pc-on-0").click().run(timeout=30)
            hs.assert_called_once()
            self.assertEqual(hs.call_args.args[1], "on")
            app.button(key="pc-off-0").click().run(timeout=30)
            self.assertEqual(hs.call_args.args[1], "off")
            self.assertEqual(len(app.exception), 0)
            st_.assert_called_with("http://ha:8123", "HT", "switch.pc")

    def test_no_config(self):
        with mock.patch.object(mod_pc, "load_config", return_value=("", "", [])):
            app = _app({}).run(timeout=30)
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.info), 1)


if __name__ == "__main__":
    unittest.main()
