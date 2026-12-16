# OpenforSmartPhoneAPP — 祝日JSON配信

スマホアプリ（BellHabit など）が読む祝日データの置き場です。アプリはここから取得するので、
**祝日が変わってもアプリを更新せず、このリポジトリのデータだけ直せば反映されます。**

| 内容 | URL |
|---|---|
| 国の一覧 | `https://raw.githubusercontent.com/rtakijp-ux/OpenforSmartPhoneAPP/main/holidays/index.json` |
| 各国（例：日本） | `https://raw.githubusercontent.com/rtakijp-ux/OpenforSmartPhoneAPP/main/holidays/JP.json` |

## しくみ
- `scripts/generate.py` が `holidays/<国コード>.json` を作ります（今年から4年分・204か国）。
  - 日本：祝日法のルールで計算（振替休日・国民の休日・特例を含む）
  - その他：Nager.Date 公開API
- GitHub Actions（`.github/workflows/update-holidays.yml`）が毎月自動で更新し、変更があるときだけコミットします。
- 手動で直したいときは `overrides/<国コード>.json`（`overrides/README.md` 参照）。

## データ形式
`{"schemaVersion":1,"countryCode":"JP","countryName":"Japan","generatedAt":"…","years":[…],"holidays":[{"date":"2026-01-01","localName":"元日","name":"New Year's Day"}]}`
