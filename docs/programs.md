# プログラム一覧

## ファイル構成

| ファイル | 種別 | 役割 |
|---|---|---|
| `app.py` | Python / Streamlit | 画面、検索制御、分類・表示 |
| `api_client.py` | Pythonモジュール | 非公式TDnet WEB-API通信 |
| `document_classifier.py` | Pythonモジュール | タイトルの書類分類 |
| `requirements.txt` | 依存定義 | Streamlit、requests、pandas |
| `.gitignore` | Git設定 | キャッシュ、仮想環境、Secrets等を除外 |

現時点ではテストコード、パッケージ設定、Dockerfile、CI/CD、Streamlit設定ファイル、起動用スクリプトはありません。

## `app.py`

### 目的

TDnet適時開示ブラウザのStreamlitエントリーポイントです。サイドバーから検索条件を受け取り、`api_client.py`でデータを取得し、`document_classifier.py`で分類した結果をHTMLテーブルとして表示します。

### 起動

```powershell
python -m streamlit run app.py
```

直接`python app.py`として実行する構成ではありません。

### インポート

| モジュール・名前 | 用途 |
|---|---|
| `streamlit as st` | UI、キャッシュ、Session State、メッセージ |
| `pandas as pd` | 結果表のDataFrameとHTML変換 |
| `datetime.date` | 日付入力と型注釈 |
| `datetime.timedelta` | 現行コードでは未使用 |
| `api_client` | API検索関数 |
| `classify_items` | 一覧項目の分類 |
| `ALL_CATEGORIES` | 分類フィルタの選択肢 |

`timedelta`はインポートされていますが、`app.py`内では使用されていません。

### ページ設定

```text
page_title = "TDnet 適時開示ブラウザ"
page_icon  = "📄"
layout     = "wide"
```

### CSS

`st.markdown(..., unsafe_allow_html=True)`で次のスタイルを定義します。

- 資料リンク
- 分類別バッジ
- XBRLバッジ
- メトリクス用クラス

メトリクスは実際には`st.metric()`を使用しており、定義された`.metric-row`、`.metric-box`系CSSは現行表示処理から参照されません。

### サイドバー

#### 検索方法

```python
["日付指定", "最新一覧", "証券コード", "証券コード＋日付"]
```

先頭の「日付指定」が初期選択です。

#### 証券コード入力

「証券コード」と「証券コード＋日付」のときだけ表示します。空白の場合はAPIを呼ばず、警告を表示して`st.stop()`します。

#### 日付入力

「日付指定」と「証券コード＋日付」のときだけ、開始日・終了日を2列で表示します。両方とも当日が初期値です。

#### 分類フィルタ

`ALL_CATEGORIES`の複数選択です。初期状態では全分類が選択されています。

#### 取得件数

「最新一覧」「証券コード」「証券コード＋日付」で表示します。

```text
最小 10 / 最大 300 / 初期値 300 / 刻み 10
```

#### 検索ボタン

`type="primary"`、横幅いっぱいで表示します。

### `_load_data()`

```python
@st.cache_data(ttl=120, show_spinner=False)
def _load_data(
    mode: str,
    code: str,
    s_date: date | None,
    e_date: date | None,
    lim: int,
) -> list[dict]:
```

検索方法に応じてAPIクライアント関数へ振り分けます。

| `mode` | 呼び出し |
|---|---|
| `最新一覧` | `api_client.fetch_recent(limit=lim)` |
| `証券コード` | `api_client.fetch_by_code(code, limit=lim)` |
| `日付指定` | 両日ありなら`fetch_by_date_range()`、開始日のみなら`fetch_by_date()` |
| `証券コード＋日付` | `fetch_by_code_and_date_range()` |
| その他 | 空リスト |

戻り値はAPI項目辞書のリストです。TTLは120秒で、Streamlit既定のキャッシュキーに引数が含まれます。

### メイン処理

初回表示、または検索ボタン押下時にだけ次を実行します。

1. `loaded`をSession Stateへ保存
2. 必須の証券コードを検証
3. スピナーを表示して`_load_data()`を呼ぶ
4. 例外時はAPI通信エラーを表示して停止
5. `classify_items()`で分類
6. 分類が1つ以上選択されていれば絞り込み
7. 結果を`session_state["items"]`へ保存

初回処理後はSession Stateの結果を表示します。結果が空なら情報メッセージを表示して停止します。

### メトリクス

| ラベル | 算出方法 |
|---|---|
| 検索結果 | `len(items)` |
| XBRL付き | `url_xbrl`がtruthyな項目数 |
| 書類種別数 | `category`の重複を除いた数 |

### `_make_badge()`

```python
def _make_badge(category: str) -> str:
```

分類名を`<span>`へ埋め込んだHTML文字列を返します。CSSクラス用に`&`を`\&`へ置換します。

### `_make_xbrl_badge()`

```python
def _make_xbrl_badge(url_xbrl) -> str:
```

`url_xbrl`が空でなければ`XBRL`バッジのHTML、空なら空文字を返します。URL自体をリンクとして表示する機能ではありません。

### `_make_doc_link()`

```python
def _make_doc_link(url: str, title: str) -> str:
```

URLとタイトルをHTMLの`<a>`要素へ直接埋め込み、別タブで開くリンクを返します。

### 結果表

各項目を日本語の表示列へ変換し、DataFrameを作成します。

```python
df = pd.DataFrame(rows)
st.markdown(
    df.to_html(escape=False, index=False),
    unsafe_allow_html=True,
)
```

HTMLエスケープを無効にしてリンクとバッジを有効化しています。API由来文字列に対する個別エスケープやURL検証はありません。

## `api_client.py`

### 目的

やのしん提供の非公式TDnet WEB-APIへ同期GETリクエストを送り、レスポンスの`items[].Tdnet`を辞書リストとして返します。

### 定数

```python
BASE_URL = "https://webapi.yanoshin.jp/webapi/tdnet/list/"
API_MAX_LIMIT = 300
```

### `_build_url()`

```python
def _build_url(
    condition: str,
    limit: int = 300,
    has_xbrl: bool = False,
) -> str:
```

条件をパスへ連結して`.json`を付けます。

- `limit != 300`なら`limit=<値>`を追加
- `has_xbrl=True`なら`hasXBRL=1`を追加
- 両方あれば`&`で連結

引数のURLエンコードや妥当性検証は行いません。

### `_fetch()`

```python
def _fetch(url: str) -> dict:
```

- `requests.get()`
- タイムアウト30秒
- `raise_for_status()`でHTTPエラーを例外化
- `response.json()`でJSONを辞書化

例外はこの関数で捕捉しません。

### `_extract_items()`

```python
def _extract_items(data: dict) -> list[dict]:
```

`data.get("items", [])`を反復し、各要素の`entry.get("Tdnet", {})`を戻り値へ追加します。

### `_iter_dates()`

```python
def _iter_dates(start: date, end: date):
```

開始日から終了日まで、両端を含めて1日ずつyieldするジェネレーターです。開始日が終了日より後なら何もyieldしません。

### `fetch_recent()`

```python
def fetch_recent(
    limit: int = 300,
    has_xbrl: bool = False,
) -> list[dict]:
```

`recent`条件を使用します。`limit`は`min(limit, 300)`で上側だけ制限します。負数や0の検証はありませんが、画面からは10～300だけが渡ります。

### `fetch_by_code()`

```python
def fetch_by_code(
    code: str,
    limit: int = 300,
    has_xbrl: bool = False,
) -> list[dict]:
```

コードの前後空白を除去し、空ならリクエストせず空リストを返します。それ以外はコード文字列を条件としてURLへ連結します。複数コードはハイフン区切りです。

### `fetch_by_date()`

```python
def fetch_by_date(
    target_date: date,
    limit: int = 300,
    has_xbrl: bool = False,
) -> list[dict]:
```

日付を`%Y%m%d`へ変換して条件に使います。最大300件です。

### `fetch_by_date_range()`

```python
def fetch_by_date_range(
    start_date: date,
    end_date: date,
    limit: int = 300,
    has_xbrl: bool = False,
) -> list[dict]:
```

- 同日: `fetch_by_date()`へ渡し、指定`limit`を使用
- 複数日: 各日を`limit=300`で取得
- 日付間: 0.3秒待機
- 結合後: `pubdate`文字列の降順

複数日の場合、関数引数`limit`は各リクエストに使用されず、常に`API_MAX_LIMIT`の300件です。各日300件を超えるデータをページングする処理はありません。

### `fetch_by_code_and_date_range()`

```python
def fetch_by_code_and_date_range(
    code: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    limit: int = 300,
    has_xbrl: bool = False,
) -> list[dict]:
```

1. `fetch_by_code()`でコードの最新最大`limit`件を取得
2. 日付条件があれば、各`pubdate`の空白より前を抽出
3. `date.fromisoformat()`で日付化
4. 開始日未満、終了日超過を除外
5. `pubdate`が空または不正な項目を除外

日付条件が両方ともなければコード検索結果をそのまま返します。

## `document_classifier.py`

### 目的

TDnetのタイトルを部分一致キーワードで分類します。

### `CATEGORY_RULES`

`(分類名, キーワード一覧)`の順序付きリストです。優先順位はリスト順で、キーワードのいずれかに一致すると以降の分類は調べません。

```python
CATEGORY_RULES: list[tuple[str, list[str]]]
```

ルールの全内容は[データフロー](data-flow.md#分類)を参照してください。

### `ALL_CATEGORIES`

```python
ALL_CATEGORIES: list[str] = [
    name for name, _ in CATEGORY_RULES
] + ["その他"]
```

分類フィルタの選択肢として使用します。

### `classify()`

```python
def classify(title: str) -> str:
```

タイトルに各キーワードが含まれるかを`kw in title`で判定します。最初に一致した分類名を返し、一致しなければ`その他`を返します。

正規表現、大小文字を無視した比較、文字正規化は使用しません。

### `classify_items()`

```python
def classify_items(items: list[dict]) -> list[dict]:
```

各入力辞書を`dict(item)`で浅くコピーし、`category`を追加します。入力リストと元の辞書自体は変更しません。辞書内に入れ子の可変値があれば、それは浅いコピーのため共有されます。

## `requirements.txt`

```text
streamlit
requests
pandas
```

用途:

- `streamlit`: Webアプリ
- `requests`: API通信
- `pandas`: 表の生成

バージョン指定はありません。インストール時点の依存解決結果が環境によって変わる可能性があります。

## `.gitignore`

次をGit管理から除外します。

```text
__pycache__/
*.pyc
.streamlit/secrets.toml
.env
venv/
.venv/
```

ローカルPythonキャッシュ、仮想環境、将来使用する可能性がある環境変数・Streamlit Secretsを対象としています。

## 内部依存関係

```mermaid
flowchart LR
    APP[app.py] --> ST[streamlit]
    APP --> PD[pandas]
    APP --> API[api_client.py]
    APP --> CLS[document_classifier.py]
    API --> REQ[requests]
    API --> DT[datetime]
    API --> TIME[time]
```

`api_client.py`と`document_classifier.py`はStreamlitへ依存しないため、単独のPythonコードから呼び出せます。

## 変更時の主な影響範囲

| 変更 | 影響 |
|---|---|
| APIベースURL・応答形式 | `api_client.py`の取得・抽出 |
| 検索方法追加 | `app.py`のUIと`_load_data()`、必要に応じて`api_client.py` |
| 分類追加・優先順変更 | `document_classifier.py`と`app.py`のバッジCSS |
| 表示列追加 | `app.py`のDataFrame構築 |
| キャッシュ時間変更 | `app.py`の`@st.cache_data` |
| 取得上限変更 | `api_client.py`の`API_MAX_LIMIT`と`app.py`のスライダー |

分類名を追加する場合、分類ロジックだけでなく対応する`.badge-<分類名>`のCSSも追加しないと、白文字だけで背景色がない表示になる可能性があります。
