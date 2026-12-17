"""zh-tw-guard: rewrite simplified Chinese characters in the final reply to Taiwan traditional.

Models asked to write Taiwan traditional Chinese (especially small local models) now and then slip
in simplified characters (说, 让, 刚). OpenCC's s2tw converts them with phrase context, but run over
the whole reply it also rewrites characters that are already valid in Taiwan (台→臺, 雇→僱). So only
the positions whose original character is outside Big5 (cp950) take the converted character; every
character a Taiwan reader already accepts is left alone.

Code (fenced blocks and inline `code`) is skipped by default. Any failure leaves the reply unchanged:
the plugin never withholds or breaks a reply.
"""
import logging
import re
import shutil
import subprocess

logger = logging.getLogger(__name__)

_CODE = re.compile(r"(```.*?(?:```|\Z)|~~~.*?(?:~~~|\Z)|`[^`\n]+`)", re.S)
_DEFAULTS = {"opencc_path": "", "platforms": [], "skip_code": True}


def _is_han(ch: str) -> bool:
    return "\u3400" <= ch <= "\u9fff" or "\U00020000" <= ch <= "\U0003134f"


def _in_big5(ch: str) -> bool:
    try:
        ch.encode("cp950")
        return True
    except UnicodeEncodeError:
        return False


def _bad(ch: str) -> bool:
    return _is_han(ch) and not _in_big5(ch)


def _opencc(text: str, binary: str) -> str:
    out = subprocess.run([binary, "-c", "s2tw"], input=text, capture_output=True, text=True,
                         timeout=5, check=True).stdout
    if out.endswith("\n") and not text.endswith("\n"):
        out = out[:-1]
    return out


def _fix_plain(text: str, binary: str) -> str:
    if not any(_bad(ch) for ch in text):
        return text
    conv = _opencc(text, binary)
    if len(conv) == len(text):
        return "".join(c if (_bad(o) and not _bad(c)) else o for o, c in zip(text, conv))
    # A phrase conversion changed the length, so positions no longer line up: convert the bad
    # characters one by one instead (loses phrase context, keeps everything else intact).
    bad = sorted({ch for ch in text if _bad(ch)})
    out = _opencc("\n".join(bad), binary).split("\n")
    table = {b: o for b, o in zip(bad, out) if len(o) == 1 and not _bad(o)}
    return "".join(table.get(ch, ch) for ch in text)


def fix_text(text: str, opencc_path: str = "", skip_code: bool = True):
    """Return the fixed text, or None when nothing changed (or OpenCC is unavailable)."""
    if not text or not any(_bad(ch) for ch in text):
        return None
    binary = opencc_path or shutil.which("opencc")
    if not binary:
        logger.warning("zh-tw-guard: opencc not found (install it, or set opencc_path)")
        return None
    try:
        if skip_code:
            parts = _CODE.split(text)  # odd indexes are code spans
            fixed = "".join(p if i % 2 else _fix_plain(p, binary) for i, p in enumerate(parts))
        else:
            fixed = _fix_plain(text, binary)
    except Exception as exc:  # leave the reply as is
        logger.warning("zh-tw-guard: opencc failed: %s", exc)
        return None
    if fixed == text:
        return None
    logger.info("zh-tw-guard: replaced simplified characters")
    return fixed


def register(ctx):
    def setting(key):
        try:
            return ctx.get_config(key, _DEFAULTS[key])
        except Exception:
            return _DEFAULTS[key]

    def transform(response_text: str = "", platform: str = "", **kwargs):
        try:
            platforms = [str(p).lower() for p in (setting("platforms") or [])]
            if platforms and (platform or "").lower() not in platforms:
                return None
            return fix_text(response_text, setting("opencc_path"), bool(setting("skip_code")))
        except Exception as exc:
            logger.warning("zh-tw-guard: skipped: %s", exc)
            return None

    ctx.register_hook("transform_llm_output", transform, hold_stream=True)
