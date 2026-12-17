# hermes-zh-tw-guard

[English](README.md)

[Hermes Agent](https://hermes-agent.nousresearch.com/) 外掛：回覆裡混進簡體字時，自動換成台灣繁體，台灣本來就在用的字一個都不動。

**適合誰：** 用繁體中文跑 Hermes 的人，尤其是用本機小模型（Qwen 等）的人。這類模型就算在提示裡寫了「只用繁體」，偶爾還是會冒出「说」「让」「刚」。

## 怎麼運作

外掛註冊 `transform_llm_output` hook，在你看到回覆之前先處理：

1. 回覆裡沒有 Big5（cp950）以外的漢字，就什麼都不做，連程式都不會啟動。
2. 有的話，用本機的 [OpenCC](https://github.com/BYVoid/OpenCC) 指令（`s2tw`）轉換整段文字。
3. **只有原文是 Big5 以外的字，才換成轉換後的字。** 直接對整段跑 `s2tw` 會把「台」改成「臺」、「雇」改成「僱」，在台灣都是對的字，改了反而怪，所以保留原文。

```
模型：  台北的雇员说着话      （员、说、着 是簡體）
s2tw：  臺北的僱員說著話      （台、雇 也被改了）
外掛：  台北的雇員說著話      （只改 员、说、着）
```

- **不動程式碼**：預設跳過 code block 和行內 `code`（設定 `skip_code`）。
- **不會弄壞回覆**：找不到 OpenCC 或轉換失敗，回覆照原樣送出，只記一筆警告。
- **全在本機**：不連網、不呼叫模型、不花 token。
- 只換字，不換詞：「视频」會變「視頻」，不會變「影片」。

因為這個 hook 會先攔住串流（`hold_stream=True`），啟用外掛的代理人回覆會一次整段出現，不會逐字串流，使用者就不會先看到沒修正的字。只需要用在某個通訊平台的話，用下面的 `platforms` 設定限定範圍，其他地方照常串流。

## 需求

- 支援 `transform_llm_output` 和 `hold_stream` 的 Hermes Agent（在 v1.0.6 上開發和測試）。
- `opencc` 指令：macOS 用 `brew install opencc`，Debian／Ubuntu 用 `apt install opencc`。測試版本 1.4.2。
- Python 3.9 以上（Hermes 本身用的那個），不用另外裝套件。

## 安裝

```sh
hermes plugins install oscarchiu/hermes-zh-tw-guard --enable
```

要裝在預設以外的 profile，加上 `-p <profile>`：`hermes -p <profile> plugins install …`。Hermes 在新對話開始時載入外掛；通訊平台要重啟 gateway（`hermes gateway restart`）。用 `hermes plugins show zh-tw-guard` 確認。

## 設定

在桌面 App（設定 → 外掛 → zh-TW guard）或用 `hermes plugins config zh-tw-guard` 修改。

| 設定 | 預設 | 說明 |
|---|---|---|
| `platforms` | `[]` | 只處理這些平台的回覆，例如 `["line", "telegram"]`。空的＝全部平台。 |
| `skip_code` | `true` | 不動 code block 和行內 `code`。 |
| `opencc_path` | `""` | `opencc` 的完整路徑。空的＝從 `PATH` 找（gateway 的 `PATH` 沒有 Homebrew 時要設）。 |

## 測試

```sh
python3 -m unittest discover -s tests -v
hermes plugins validate .
```

## 限制

- 以 Big5 為準。少數台灣可用、但不在 Big5 裡的罕用字可能被轉換（「峯」會變「峰」）。
- OpenCC 把某個詞轉成不同長度時，外掛改成逐字轉換那些簡體字，會失去詞的上下文（很少見）。
- Big5 裡也有的簡體字抓不到：「干净」會變「干淨」（「净」有改，「干」沒改）。
- 模型的思考內容、工具呼叫之間的說明不算最後的回覆，不會被修正。

## 移除

```sh
hermes plugins remove zh-tw-guard
```

## 致謝與授權

使用 [OpenCC](https://github.com/BYVoid/OpenCC) 指令（Apache-2.0），沒有內含它的任何檔案。
MIT 授權，見 [LICENSE](LICENSE)。
