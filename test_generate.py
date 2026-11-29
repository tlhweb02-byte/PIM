"""图片生成接口的离线测试（不连宝尊）：python -m unittest test_generate"""
import unittest
from datetime import datetime
from unittest import mock

import requests

from modules.baozun_expand import generate_api as ga


class FakeResp:
  def __init__(self, data):
    self.data = data
    self.text = str(data)

  def json(self):
    return self.data


def make_gen(responses):
  """responses: 依次返回的结果；Exception 实例表示该次请求抛错"""
  api = mock.Mock()
  calls = []

  def request(method, path, **kw):
    calls.append((path, kw.get("json")))
    r = responses.pop(0)
    if isinstance(r, Exception):
      raise r
    return FakeResp(r)

  api._request.side_effect = request
  gen = ga.BaozunGenerateAPI(api)
  gen._emp = ("JM000001", "测试")
  return gen, calls


DONE_BATCH = {"success": True, "data": [{"batchCode": "abcd1234", "status": 20,
              "artImageGenerateRecordVOList": [{"responseImageUrl": "https://x/1.png", "imageSize": "1MB"}]}]}
RUNNING_BATCH = {"success": True, "data": [{"batchCode": "abcd1234", "status": 10}]}


class GenerateTests(unittest.TestCase):
  def test_payload_number_clamped(self):
    self.assertEqual(ga.build_payload("e", "n", "p", "悠船 v6.1", "1:1", number=1)["generateNumber"], 1)
    self.assertEqual(ga.build_payload("e", "n", "p", "悠船 v6.1", "1:1", number=9)["generateNumber"], 4)
    self.assertEqual(ga.build_payload("e", "n", "p", "悠船 v6.1", "1:1")["generateNumber"], 4)

  @mock.patch("time.sleep")
  def test_wait_survives_poll_timeouts(self, _):
    gen, _ = make_gen([requests.ReadTimeout(), RUNNING_BATCH, requests.ConnectionError(), DONE_BATCH])
    self.assertEqual(gen.wait("abcd1234"), ["https://x/1.png"])

  @mock.patch("time.sleep")
  def test_wait_gives_up_after_many_errors(self, _):
    gen, _ = make_gen([requests.ReadTimeout()] * ga.MAX_POLL_ERRORS)
    with self.assertRaisesRegex(ValueError, "仍在宝尊生成"):
      gen.wait("abcd1234")

  def test_create_timeout_recovers_existing_batch(self):
    now = datetime.now(ga.CST).strftime("%Y-%m-%d %H:%M:%S")
    listing = {"success": True, "data": [{"batchCode": "feed5678", "generateChannel": 250,
                                          "prompt": "苹果", "createTime": now}]}
    gen, calls = make_gen([requests.ReadTimeout(), listing])
    self.assertEqual(gen.create("苹果", "悠船 v6.1", "1:1", number=1), "feed5678")
    self.assertEqual(calls[0][1]["generateNumber"], 1)

  @mock.patch("time.sleep")
  def test_create_timeout_without_batch_says_not_charged(self, _):
    gen, _ = make_gen([requests.ReadTimeout(), {"success": True, "data": []}])
    with self.assertRaisesRegex(ValueError, "未扣额度"):
      gen.create("苹果", "悠船 v6.1", "1:1")


if __name__ == "__main__":
  unittest.main()
