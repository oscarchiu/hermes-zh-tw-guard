"""Run with: python3 -m unittest discover -s tests  (needs the opencc CLI on PATH)."""
import importlib.util
import pathlib
import shutil
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("zh_tw_guard", ROOT / "__init__.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


class FakeCtx:
    def __init__(self, settings=None):
        self.settings = settings or {}
        self.hooks = {}

    def get_config(self, key, default=None):
        return self.settings.get(key, default)

    def register_hook(self, name, callback, hold_stream=False):
        self.hooks[name] = (callback, hold_stream)


@unittest.skipUnless(shutil.which("opencc"), "opencc CLI not installed")
class FixText(unittest.TestCase):
    def test_simplified_is_fixed(self):
        self.assertEqual(guard.fix_text("他刚才说要去吃饭。"), "他剛才說要去吃飯。")

    def test_taiwan_characters_are_kept(self):
        # s2tw alone would give 臺 and 僱; these are valid in Taiwan and must stay.
        self.assertEqual(guard.fix_text("台北的雇员说着话"), "台北的雇員說著話")

    def test_clean_text_returns_none(self):
        self.assertIsNone(guard.fix_text("台灣的雇主說，裡面有麵。"))
        self.assertIsNone(guard.fix_text("plain English, no Chinese"))
        self.assertIsNone(guard.fix_text(""))

    def test_code_is_skipped(self):
        text = "这样写：`print('说')`\n```\n# 注释 说明\n```\n完成了"
        self.assertEqual(guard.fix_text(text), "這樣寫：`print('说')`\n```\n# 注释 说明\n```\n完成了")

    def test_code_fixed_when_skip_off(self):
        self.assertEqual(guard.fix_text("`说`", skip_code=False), "`說`")

    def test_other_scripts_untouched(self):
        self.assertEqual(guard.fix_text("Xin chào 说 gửi 😀 こんにちは"), "Xin chào 說 gửi 😀 こんにちは")

    def test_missing_opencc_leaves_reply(self):
        self.assertIsNone(guard.fix_text("说", opencc_path="/nonexistent/opencc"))


@unittest.skipUnless(shutil.which("opencc"), "opencc CLI not installed")
class Register(unittest.TestCase):
    def test_registers_held_hook(self):
        ctx = FakeCtx()
        guard.register(ctx)
        callback, hold = ctx.hooks["transform_llm_output"]
        self.assertTrue(hold)
        self.assertEqual(callback(response_text="说", platform="cli"), "說")

    def test_platform_filter(self):
        ctx = FakeCtx({"platforms": ["line"]})
        guard.register(ctx)
        callback, _ = ctx.hooks["transform_llm_output"]
        self.assertIsNone(callback(response_text="说", platform="cli"))
        self.assertEqual(callback(response_text="说", platform="LINE"), "說")


if __name__ == "__main__":
    unittest.main()
