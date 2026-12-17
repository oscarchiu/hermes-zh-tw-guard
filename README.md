# hermes-zh-tw-guard

[繁體中文](README.zh-TW.md)

A [Hermes Agent](https://hermes-agent.nousresearch.com/) plugin that fixes simplified Chinese characters
that slip into replies meant to be in Taiwan traditional Chinese, and leaves characters that are already valid
traditional (Big5) alone.

**Who it is for:** people who run Hermes in Traditional Chinese, especially with a small local model (Qwen
and friends), where a prompt rule like "traditional characters only" still lets the odd 说, 让 or 刚 through.

## How it works

The plugin registers a `transform_llm_output` hook, so it sees the final reply before you do:

1. If the reply has no Han character outside Big5 (cp950), nothing happens: no process is started.
2. Otherwise it runs the local [OpenCC](https://github.com/BYVoid/OpenCC) CLI (`s2tw`) on the text.
3. It keeps the converted character **only where the original was outside Big5**. Running `s2tw` over a whole
   reply also turns 台 into 臺 and 雇 into 僱, which are valid in Taiwan and would look odd; those stay as written.

```
model:   台北的雇员说着话      (员, 说, 着 are simplified)
s2tw:    臺北的僱員說著話      (also rewrote 台 and 雇)
plugin:  台北的雇員說著話      (only 员, 说, 着 changed)
```

- **Code is left alone**: fenced blocks and inline `code` are skipped (setting `skip_code`).
- **It cannot break a reply**: if OpenCC is missing or fails, the reply goes out unchanged and a warning is logged.
- **Local only**: no network, no model call, no tokens.
- It changes characters, not vocabulary: 视频 becomes 視頻, not 影片.

Because the hook holds the stream (`hold_stream=True`), replies on agents with the plugin enabled arrive in
one piece instead of streaming, so the user never sees the unfixed text. If you only need it on a messaging
channel, limit it with `platforms` (below) and keep streaming elsewhere.

## Requirements

- Hermes Agent with `transform_llm_output` and `hold_stream` (built and tested on v1.0.6).
- The `opencc` command: `brew install opencc` (macOS), `apt install opencc` (Debian/Ubuntu). Tested with 1.4.2.
- Python 3.9+ (whatever Hermes runs on); no Python packages to install.

## Install

1. Install OpenCC first (see Requirements) and check that `opencc --version` works. Without it the plugin
   still loads but changes nothing; it only logs a warning on each reply that needed fixing.
2. Install the plugin:

   ```sh
   hermes plugins install oscarchiu/hermes-zh-tw-guard --enable
   ```

   For a profile other than the default one, add `-p <profile>`: `hermes -p <profile> plugins install …`.
   Hermes loads plugins when a session starts; restart the gateway (`hermes gateway restart`) for messaging
   platforms.
3. Check that it actually converts, not just that it is installed (`hermes plugins show` only proves the
   latter). Start a new session and ask the agent to repeat `他刚才说` word for word; the reply should read
   `他剛才說`, and the Hermes log should have a line `zh-tw-guard: replaced simplified characters`:

   ```sh
   grep zh-tw-guard ~/.hermes/logs/agent.log | tail -3
   ```

   (For a profile: `~/.hermes/profiles/<profile>/logs/agent.log`.) A line `opencc not found` means step 1 is
   missing on the `PATH` Hermes runs with; set `opencc_path`.

## Settings

Edit them in the Desktop app (Settings → Plugins → zh-TW guard) or with `hermes plugins config zh-tw-guard`.

| Setting | Default | Meaning |
|---|---|---|
| `platforms` | `[]` | Only fix replies on these platforms, e.g. `["line", "telegram"]`. Use the names Hermes uses for platforms (the keys under `platforms:` in `config.yaml`, plus `cli`). Empty = every platform. |
| `skip_code` | `true` | Leave fenced code blocks and inline `code` untouched. |
| `opencc_path` | `""` | Full path to `opencc`. Empty = look it up on `PATH` (set it if the gateway runs without Homebrew on `PATH`). |

## Test (for contributors)

In a clone of this repository (`git clone https://github.com/oscarchiu/hermes-zh-tw-guard.git`):

```sh
python3 -m unittest discover -s tests -v
hermes plugins validate .
```

## Limits

- Big5 is the yardstick. A few rare characters that are fine in Taiwan sit outside Big5 and may get converted
  (峯 becomes 峰).
- When OpenCC turns a phrase into one of a different length, the plugin falls back to converting the bad
  characters one by one, which loses phrase context (rare).
- Simplified characters that also exist in Big5 are not detected: 干净 becomes 干淨 (净 fixed, 干 kept).
- Simplified text you want to keep (a quote, a product name) is converted too; there is no per-message
  switch. Put it in inline `code` and it is left alone.
- Model reasoning and commentary between tool calls are not part of the final reply and are not fixed.

## Uninstall

```sh
hermes plugins remove zh-tw-guard
```

## Credits and license

Uses the [OpenCC](https://github.com/BYVoid/OpenCC) CLI (Apache-2.0); nothing from it is bundled.
MIT, see [LICENSE](LICENSE).
