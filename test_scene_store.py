"""场景图暂存的离线测试：python -m unittest test_scene_store"""
import io
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

from modules import scene_store


def _image(fmt="JPEG", color=(10, 20, 30)):
  buf = io.BytesIO()
  Image.new("RGB", (8, 8), color).save(buf, fmt)
  return buf.getvalue()


class SceneStoreTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.patch = mock.patch.object(scene_store, "DIR", Path(self.tmp.name) / "scene")
    self.patch.start()

  def tearDown(self):
    self.patch.stop()
    self.tmp.cleanup()

  def test_save_and_load(self):
    data = _image()
    url = scene_store.save(data)
    name = url.rsplit("/", 1)[1]
    self.assertTrue(url.startswith(scene_store.URL_PREFIX))
    self.assertRegex(name, r"^[0-9a-f]{32}\.jpg$")
    self.assertEqual(scene_store.load(name), (data, "image/jpeg"))
    self.assertEqual(scene_store.save(_image("PNG"))[-4:], ".png")
    self.assertEqual(scene_store.save(_image("WEBP"))[-5:], ".webp")

  def test_same_image_reuses_file_and_restarts_7_days(self):
    data = _image()
    day = 86400
    url = scene_store.save(data, now=1000 * day)
    self.assertEqual(scene_store.save(data, now=1006 * day), url)  # 同一张图不多存
    self.assertEqual(len(list(scene_store.DIR.iterdir())), 1)
    name = url.rsplit("/", 1)[1]
    self.assertIsNotNone(scene_store.load(name, now=1012 * day))  # 第 6 天重新上传，从那天起再算 7 天
    self.assertIsNone(scene_store.load(name, now=1013.5 * day))
    self.assertFalse((scene_store.DIR / name).exists())

  def test_rejects_bad_files(self):
    with self.assertRaisesRegex(ValueError, "图片"):
      scene_store.save(b"not an image")
    buf = io.BytesIO()
    Image.new("RGB", (4, 4)).save(buf, "GIF")
    with self.assertRaisesRegex(ValueError, "JPG"):
      scene_store.save(buf.getvalue())
    with mock.patch.object(scene_store, "MAX_BYTES", 10):
      with self.assertRaisesRegex(ValueError, "MB"):
        scene_store.save(_image())
    for bad in ("", "../x.jpg", "a" * 32 + ".gif", "A" * 32 + ".jpg"):
      self.assertIsNone(scene_store.load(bad))

  def test_cleanup(self):
    now = time.time()
    old = scene_store.save(_image(color=(1, 1, 1)), now=now - 8 * 86400).rsplit("/", 1)[1]
    new = scene_store.save(_image(color=(2, 2, 2)), now=now).rsplit("/", 1)[1]  # 存新图时顺手清掉过期的
    self.assertFalse((scene_store.DIR / old).exists())
    self.assertTrue((scene_store.DIR / new).exists())
    part = scene_store.DIR / ("b" * 32 + ".part")
    part.write_bytes(b"x")
    os.utime(part, (now - 7200, now - 7200))
    other = scene_store.DIR / "README.txt"
    other.write_text("keep")
    self.assertEqual(scene_store.cleanup(now), 1)
    self.assertFalse(part.exists())
    self.assertTrue(other.exists())  # 不认识的文件不碰


if __name__ == "__main__":
  unittest.main()
