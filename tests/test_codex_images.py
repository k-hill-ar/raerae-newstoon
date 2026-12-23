"""Codex 그림 넣기 시험 (네트워크 없음):  python -m unittest tests/test_codex_images.py"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import codex_images as c  # noqa: E402
import discord_bot  # noqa: E402

SLUG = "2026-12-22-img"
SIZES = {"16:9": (900, 506), "2:3": (900, 1350), "4:3": (900, 675), "5:4": (900, 720)}


class Publish(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        (self.t / "docs" / SLUG).mkdir(parents=True)
        for n in ("image-prompts.json", "meta.json"):
            shutil.copy(ROOT / "docs" / SLUG / n, self.t / "docs" / SLUG / n)
        self.src = self.t / "in"
        self.src.mkdir()
        self.p = mock.patch.object(c.g, "DOCS", self.t / "docs")
        self.p.start()
        self.spec = c.load(SLUG)
        for p in self.spec["panels"]:
            if not p.get("stock"):
                Image.new("RGB", SIZES[c.ratio_of(p)], "blue").save(self.src / f"{p['id']}.jpg")
        self.img = self.t / "docs" / SLUG / "img"

    def tearDown(self):
        self.p.stop()
        shutil.rmtree(self.t)

    def test_full_set_then_nano_skips_all(self):
        c.publish(SLUG, self.src)
        self.assertEqual(len(list(self.img.glob("p*.jpg"))), 9)
        with mock.patch.object(c.g, "draw", side_effect=AssertionError("다시 그리면 안 됨")):
            self.assertEqual(c.g.run(SLUG, dry=True), [])

    def test_missing_or_wrong_changes_nothing(self):
        (self.src / "p5.jpg").unlink()
        Image.new("RGB", (900, 900)).save(self.src / "p4.jpg")
        (self.src / "p6.jpg").write_text("not an image")
        with self.assertRaises(SystemExit) as e:
            c.publish(SLUG, self.src)
        for s in ("p4: 비율", "p5: 그림 없음", "p6: 그림 파일"):
            self.assertIn(s, str(e.exception.code))
        self.assertFalse(self.img.exists())

    def test_redo_single_panel(self):
        c.publish(SLUG, self.src)
        before = (self.img / "p1.jpg").read_bytes()
        for f in self.src.glob("*.jpg"):
            f.unlink()
        Image.new("RGB", SIZES["4:3"], "red").save(self.src / "p4.jpg")
        c.publish(SLUG, self.src)
        self.assertEqual(before, (self.img / "p1.jpg").read_bytes())
        self.assertEqual((self.src / "p4.jpg").read_bytes(), (self.img / "p4.jpg").read_bytes())

    def test_request_message(self):
        sent = []
        with mock.patch.object(discord_bot, "CFG", json.loads((ROOT / "config/settings.json").read_text("utf-8"))), \
             mock.patch.object(discord_bot, "api", lambda m, p, b=None: sent.append(b["content"])):
            discord_bot.cmd_codex_request(SLUG)
        self.assertIn("config/codex-images.md", sent[0])
        self.assertLess(len(sent[0]), 1900)

    def test_webhook_only_for_sending(self):
        hook = "https://discord.com/api/webhooks/123/abc-DEF_1"
        for env in ({"DISCORD_WEBHOOK_URL": hook, "DISCORD_BOT_TOKEN": ""}, {"DISCORD_BOT_TOKEN": hook, "DISCORD_WEBHOOK_URL": ""}):
            with mock.patch.dict("os.environ", env):
                cfg = discord_bot.load_config()
            self.assertEqual((cfg["webhook"], cfg["token"]), (hook, ""))
        with mock.patch.dict("os.environ", {"DISCORD_WEBHOOK_URL": "https://evil.example/api/webhooks/1/a"}):
            with self.assertRaises(SystemExit) as e:
                discord_bot.load_config()
        self.assertNotIn("evil", str(e.exception.code))
        seen = []

        class R:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self): return b"{}"
        with mock.patch.dict("os.environ", {"DISCORD_WEBHOOK_URL": hook}), \
             mock.patch.object(sys, "argv", ["x", "notify", "시험"]), \
             mock.patch.object(discord_bot.urllib.request, "urlopen", lambda r, timeout: seen.append(r) or R()):
            discord_bot.main()
        self.assertEqual(seen[0].full_url, hook + "?wait=true")
        self.assertNotIn("Authorization", seen[0].headers)


if __name__ == "__main__":
    unittest.main()
