# データフローと入出力

## 概要

`tdnet_get2`のデータ処理は、検索操作のたびに非公式TDnet WEB-APIからJSONを取得し、メモリ内で分類・絞り込み・表示する一方向の流れです。

```mermaid
flowchart TD
    COND[画面の検索条件] --> LOAD[_load_data]
    LOAD --> CLIENT[api_client]
    CLIENT --> URL[リクエストURL生成]
    URL --> GET[HTTPS GET<br/>timeout 30秒]
    GET --> JSON[APIレスポンスJSON]
    JSON --> EXTRACT[items[].Tdnetを抽出]
    EXTRACT --> CACHE[120秒キャッシュ]
    CACHE --> CLASSIFY[タイトル分類<br/>category追加]
    CLASSIFY --> FILTER[分類フィルタ]
    FILTER --> SESSION[Session State<br/>items]
    SESSION --> DF[pandas DataFrame]
    DF --> HTML[HTMLテーブル]
    HTML --> BROWSER[ブラウザ表示]
    BROWSER -->|タイトルをクリック| DOC[開示資料]
```

ファイルへの入力・出力はありません。すべての中間データはPythonの辞書・リスト、Streamlitキャッシュ、Session State、pandas DataFrameとしてメモリ内に存在します。

## 画面入力

### 検索方法

`app.py`は次の4つから1つを受け取ります。

| 画面値 | APIクライアント関数 | 処理 |
|---|---|---|
| `日付指定` | `fetch_by_date_range()` | 日ごとに取得して結合 |
| `最新一覧` | `fetch_recent()` | 最新順を取得 |
| `証券コード` | `fetch_by_code()` | 指定コードを取得 |
| `証券コード＋日付` | `fetch_by_code_and_date_range()` | コードで取得後、日付をローカル絞り込み |

### 証券コード

- 対象: 「証券コード」「証券コード＋日付」
- 入力例: `7203`
- 複数入力例: `7203-9984`
- 空欄: 警告を表示して処理停止
- 前後の空白: `fetch_by_code()`で除去
- 形式検証: なし
- URLエンコード: なし

画面のプレースホルダーは4桁数字を例示していますが、非公式APIの公開仕様は英字を含む証券コードにも対応しています。

### 開始日・終了日

- 対象: 「日付指定」「証券コード＋日付」
- 初期値: どちらもアプリ実行日
- 型: `datetime.date`
- 範囲: 両端を含む
- 開始日と終了日の順序検証: なし

Streamlitの日付入力により、通常は両方の値が常に存在します。

### 書類種別

初期状態では9分類すべてが選択されています。

選択が1つ以上ある場合だけ、その分類に含まれる項目へ絞り込みます。何も選択しなかった場合、実装上は「0件」ではなく、分類フィルタを行わず全項目を表示します。

### 取得件数

- 対象: 「最新一覧」「証券コード」「証券コード＋日付」
- 範囲: 10～300
- ステップ: 10
- 初期値: 300

「日付指定」ではスライダーを表示せず、内部値300を使用します。複数日の取得では各日について300件を指定します。

### 検索操作

初回表示時は検索ボタンを押さなくても、初期条件の当日検索を実行します。2回目以降は「検索」を押すと入力中の条件を反映します。

検索条件や分類を変更するとStreamlit自体は再実行されますが、検索ボタンを押さなければ既存の`session_state["items"]`を表示し続けます。

## APIリクエスト

### 基本形式

```text
https://webapi.yanoshin.jp/webapi/tdnet/list/<条件>.json[?limit=<件数>&hasXBRL=1]
```

現行の画面からは`has_xbrl=True`を渡す経路がないため、`hasXBRL=1`は通常付与されません。各公開関数をPythonから直接呼び出す場合だけ指定できます。

`limit=300`の場合、`_build_url()`は`limit`クエリ自体を省略します。これはAPI既定値が300件であることを前提としています。

### 最新一覧

入力:

```text
mode = "最新一覧"
limit = 10～300
```

リクエスト例:

```text
https://webapi.yanoshin.jp/webapi/tdnet/list/recent.json?limit=100
```

300件の場合:

```text
https://webapi.yanoshin.jp/webapi/tdnet/list/recent.json
```

### 証券コード

入力:

```text
code = "7203"
limit = 10～300
```

リクエスト例:

```text
https://webapi.yanoshin.jp/webapi/tdnet/list/7203.json?limit=100
```

複数コード:

```text
https://webapi.yanoshin.jp/webapi/tdnet/list/7203-9984.json
```

### 単日

`date`を`YYYYMMDD`形式へ変換します。

```text
https://webapi.yanoshin.jp/webapi/tdnet/list/20260717.json
```

### 日付範囲

たとえば2026年7月15日から17日までは、範囲URLを1回呼ぶのではなく、実装上は次の3リクエストになります。

```text
GET /20260715.json
0.3秒待機
GET /20260716.json
0.3秒待機
GET /20260717.json
```

各応答から抽出したリストを結合し、`pubdate`文字列の降順に並べます。日付間だけでなく、同日内も同じ文字列キーで並びます。

非公式API自体は日付範囲条件を公開していますが、このクライアントは1日ごとに分割する実装です。

### 証券コード＋日付

例としてコード`7203`、2026年7月1日～17日、取得件数300の場合:

```text
GET /7203.json
  → 最新最大300件
  → 各pubdateの先頭の日付部分をdateへ変換
  → 2026-07-01以上かつ2026-07-17以下だけ残す
```

日付はAPIリクエスト条件に含まれません。取得した最新最大300件より古い項目は、指定期間内でも検索対象になりません。

## HTTP処理

`_fetch()`は次の処理だけを行います。

1. `requests.get(url, timeout=30)`
2. `response.raise_for_status()`
3. `response.json()`

次は実装されていません。

- 認証ヘッダー
- 独自User-Agent
- リトライ
- ページネーション
- レスポンスサイズ制限
- レート制限応答の特別処理
- JSONスキーマ検証

## API応答

確認できるJSONの概形は次のとおりです。

```json
{
  "total_count": 1,
  "condition_desc": "最新順の適時開示情報一覧",
  "items": [
    {
      "Tdnet": {
        "id": "1266648",
        "pubdate": "2026-07-17 20:00:00",
        "company_code": "51030",
        "company_name": "昭和ＨＤ",
        "title": "開示タイトル",
        "document_url": "https://webapi.yanoshin.jp/rd.php?...",
        "url_report_type_summary": null,
        "url_report_type_fs_consolidated": null,
        "url_report_type_fs_non_consolidated": null,
        "url_report_type_earnings_forecast": null,
        "url_report_type_expected_dividends": null,
        "url_xbrl": null,
        "markets_string": "東",
        "update_history": null
      }
    }
  ],
  "actions": ["recent"]
}
```

アプリはトップレベルの`total_count`、`condition_desc`、`actions`を使用しません。`items`配下の各`Tdnet`辞書だけを抽出します。

## アプリで使用するAPI項目

| 項目 | 用途 | 欠損時 |
|---|---|---|
| `pubdate` | 公開日時表示、コード＋日付の絞り込み、範囲結果の並び替え | 表示は空。コード＋日付では除外 |
| `company_code` | コード列 | 空文字。表示時に先頭4文字 |
| `company_name` | 企業名列 | 空文字 |
| `title` | タイトル列、書類分類 | 空文字、分類は「その他」 |
| `document_url` | タイトルリンク | `#`を使用 |
| `url_xbrl` | XBRL件数とバッジ | XBRLなし扱い |
| `markets_string` | 市場列 | 空文字 |

`id`、各`url_report_type_*`、`update_history`は現行画面で使用しません。取得した辞書には残りますが、表示用DataFrameへは渡しません。

## 抽出と正規化

`_extract_items()`は次の変換を行います。

```text
APIレスポンス
  data["items"] = [{"Tdnet": {...}}, ...]

Python戻り値
  [{...}, ...]
```

トップレベルに`items`がなければ空リストです。各要素に`Tdnet`がなければ、その要素について空辞書を追加します。型変換や項目名変更は行いません。

## 分類

`classify_items()`は各辞書をコピーし、`title`を分類して`category`を追加します。

```text
入力:
{
  "title": "2026年3月期 決算短信〔日本基準〕（連結）",
  ...
}

出力:
{
  "title": "2026年3月期 決算短信〔日本基準〕（連結）",
  ...,
  "category": "決算短信"
}
```

ルールは上から順に評価され、最初の一致で終了します。

| 優先順 | 分類 | 部分一致キーワード |
|---:|---|---|
| 1 | 訂正 | 訂正 |
| 2 | 決算短信 | 決算短信、四半期決算、決算報告 |
| 3 | 業績予想・修正 | 業績予想、上方修正、下方修正、通期予想、業績の修正 |
| 4 | 配当 | 配当、収益分配 |
| 5 | 自己株式 | 自己株式、ToSTNeT、N-NET |
| 6 | 人事 | 人事、取締役、代表、役員 |
| 7 | M&A・組織再編 | 合併、子会社、株式交換、分割、買収、提携 |
| 8 | 新株・資金調達 | 新株、増資、第三者割当 |
| 9 | その他 | どれにも一致しない |

大文字小文字の統一、全角半角の統一、形態素解析、本文解析は行いません。たとえば「訂正」と「決算短信」の両方を含むタイトルは「訂正」です。

## 分類フィルタ

```python
if selected_categories:
    items = [it for it in items if it["category"] in selected_categories]
```

この条件により、選択リストが空の場合はフィルタ処理を通らず、全分類が残ります。

## セッション保存

分類・フィルタ後のリストを次へ保存します。

```text
st.session_state["items"]
```

ディスクには保存しません。検索条件自体を明示的な別キーへ保存する処理もありません。Streamlitウィジェットの状態と結果リストはブラウザセッション内で管理されます。

## 表示用変換

各項目を次の表示用辞書へ変換します。

```text
{
  "公開日時": pubdate,
  "コード": company_code[:4],
  "企業名": company_name,
  "タイトル": document_urlをhrefにしたHTMLリンク,
  "種別": categoryのHTMLバッジ,
  "XBRL": url_xbrlがあればHTMLバッジ、なければ空,
  "市場": markets_string
}
```

このリストからDataFrameを作成し、HTMLテーブルへ変換します。`escape=False`のため、リンクとバッジのHTMLがそのまま描画されます。

## 出力

### ブラウザ画面

出力は次の3種類です。

1. 検索結果件数、XBRL付き件数、書類種別数
2. 結果HTMLテーブル
3. 警告、情報、APIエラーのメッセージ

CSVダウンロードやJSONエクスポート機能はありません。

### 開示資料リンク

タイトル列のリンクは`target="_blank"`で別タブを開きます。アプリサーバーが資料を代理取得・保存するのではなく、利用者のブラウザが`document_url`へ直接アクセスします。

### ログ

アプリ独自のログ出力はありません。StreamlitやPythonが標準出力・標準エラーへ出す起動ログや例外情報だけが実行ターミナルに現れます。

## 件数制約

| 経路 | 最大件数の実装 |
|---|---|
| 最新一覧 | 全体で最大300件 |
| 証券コード | 全体で最大300件 |
| 単日 | その日について最大300件 |
| 複数日 | 各日最大300件、日数分を結合 |
| 証券コード＋日付 | コードの最新最大300件を取得後に絞り込み |

日付範囲処理はAPIの1リクエスト上限を日ごとに分散しますが、1日単位の300件上限を超えてページングする処理ではありません。「全日分の全件」を無条件に保証する実装ではない点に注意してください。

## 保存されないデータ

次はリポジトリ内にも外部ストレージにも保存されません。

- API応答JSON
- 開示資料PDF
- XBRLファイル
- 検索条件
- 検索結果CSV
- 分類済みデータ

長期保存や再解析が必要な場合は、PDF・XBRLを取得して保存する別リポジトリ`tdnet_get`の用途です。
