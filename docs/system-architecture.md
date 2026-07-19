# システム構成

## 目的

`tdnet_get2`は、TDnetの適時開示一覧をWebブラウザで簡単に検索・閲覧するための小規模なStreamlitアプリです。

実行時に非公式TDnet WEB-APIから一覧JSONを取得し、タイトルをローカルルールで分類して表示します。バッチ取得、PDF保存、データベース、XBRL解析、ユーザー認証、バックグラウンドジョブは持ちません。

## システム境界

```mermaid
flowchart LR
    U[利用者のブラウザ]

    subgraph APP["tdnet_get2 / Streamlitプロセス"]
        UI[app.py<br/>検索UI・表示]
        CACHE[Streamlitデータキャッシュ<br/>TTL 120秒]
        API[api_client.py<br/>HTTPクライアント]
        CLS[document_classifier.py<br/>タイトル分類]
        SESSION[Session State<br/>検索結果]
    end

    YAPI[やのしん<br/>非公式TDnet WEB-API]
    DOC[TDnet開示資料URL<br/>PDF等]

    U -->|検索条件・検索操作| UI
    UI --> CACHE
    CACHE --> API
    API -->|HTTPS GET / JSON| YAPI
    YAPI -->|items[].Tdnet| API
    API --> CACHE
    UI --> CLS
    CLS --> UI
    UI --> SESSION
    SESSION -->|HTMLテーブル| U
    U -->|タイトルリンクを別タブで開く| DOC
```

アプリからTDnet公式サイトの一覧HTMLを直接取得する処理はありません。開示資料へのアクセスは、結果表のリンクを利用者が開いたときにブラウザ側で行われます。

## コンポーネント

### `app.py`

Streamlitアプリ全体を構成するエントリーポイントです。

- ページ設定とCSS
- 4種類の検索方法
- 証券コード、日付、分類、取得件数の入力
- API呼び出しの振り分け
- 120秒のデータキャッシュ
- タイトル分類と分類フィルタ
- セッション内の検索結果保持
- 件数メトリクスとHTMLテーブルの表示

`app.py`はインポート時に画面を構築するトップレベルスクリプトであり、`main()`関数やCLI引数はありません。

### `api_client.py`

非公式TDnet WEB-APIに対する同期HTTPクライアントです。

- ベースURL: `https://webapi.yanoshin.jp/webapi/tdnet/list/`
- HTTPライブラリ: `requests`
- タイムアウト: 30秒
- 応答形式: JSON
- 1リクエストの上限: コード上は300件
- 日付範囲: 1日ごとのリクエストに分割し、リクエスト間を0.3秒空けて結合

HTTPステータスがエラーの場合は`raise_for_status()`が例外を発生させます。再試行、指数バックオフ、レート制御、レスポンススキーマ検証は実装されていません。

### `document_classifier.py`

適時開示タイトルを順序付きキーワードルールで分類します。先に一致した分類が採用され、一致しなければ「その他」になります。

分類処理は入力辞書を直接変更せず、辞書を複製して`category`キーを追加した新しいリストを返します。

### Streamlitキャッシュ

`_load_data()`に`@st.cache_data(ttl=120)`が付いています。同じ検索方法、証券コード、日付、取得件数で再実行した場合、最長120秒はキャッシュ結果を再利用します。

キャッシュは永続データストアではありません。プロセス再起動やキャッシュ消去で失われます。API応答の辞書リストが対象で、分類後のリストはキャッシュしていません。

### Session State

検索済みの分類・フィルタ後リストを`st.session_state["items"]`へ保存します。初回表示済みかどうかは`st.session_state["loaded"]`で管理します。

検索条件や分類選択を変更しただけでは再取得・再分類されず、「検索」を押した時点で結果が更新されます。ブラウザセッションが終了すれば状態は失われます。

## 検索経路

### 日付指定

画面では開始日と終了日が常に設定されます。

```text
開始日・終了日
  → fetch_by_date_range()
  → 同日なら1リクエスト
  → 複数日なら日ごとに最大300件を取得
  → 全日分を公開日時の降順で結合
```

日付範囲全体に対する総件数上限は設けていません。ただし、各日が300件を超えた場合は超過分を取得できません。

### 最新一覧

```text
取得件数 10～300
  → fetch_recent()
  → /recent.json
```

### 証券コード

```text
証券コード（単一またはハイフン区切り）
  → fetch_by_code()
  → /<入力値>.json
```

入力値は前後の空白を除く以外、形式検証やURLエンコードをしていません。

### 証券コード＋日付

```text
証券コード
  → fetch_by_code()で最新最大300件
  → pubdateをローカルで日付に変換
  → 開始日・終了日で絞り込み
```

非公式APIへコードと日付の複合条件を送る構成ではありません。そのため、対象期間が古く、コード検索の最新300件に含まれない開示は表示されません。

## 表示処理

APIから抽出した各辞書へ`category`を追加し、選択された分類で絞り込みます。その後、次の3指標を表示します。

- 検索結果件数
- `url_xbrl`が空でない件数
- 結果に含まれる分類数

結果はpandasのDataFrameへ変換し、`DataFrame.to_html(escape=False, index=False)`のHTMLを`st.markdown(..., unsafe_allow_html=True)`で描画します。

表示列は次のとおりです。

| 表示列 | 元データ・処理 |
|---|---|
| 公開日時 | `pubdate` |
| コード | `company_code`の先頭4文字 |
| 企業名 | `company_name` |
| タイトル | `document_url`へのリンク、表示文字は`title` |
| 種別 | ローカル分類結果`category` |
| XBRL | `url_xbrl`が空でなければバッジ表示 |
| 市場 | `markets_string` |

APIは英字を含む証券コードに対応していますが、画面のコード表示は単純に先頭4文字へ切り詰めます。API上の`company_code`が5文字の場合も先頭4文字だけが表示されます。

## エラー処理

API呼び出し中の例外は`app.py`でまとめて捕捉し、画面へ`API通信エラー: ...`と表示して、その回の実行を停止します。

個別の扱いは次のとおりです。

- HTTP 4xx/5xx: `requests`のHTTP例外
- 30秒超過: タイムアウト例外
- JSON不正: JSONデコード例外
- 想定キー不足: 多くの項目は`dict.get()`により空値として継続
- `items`がない: 空リスト
- `items`内に`Tdnet`がない: 空辞書を結果項目として追加
- 公開日がISO日付に変換できない: 「証券コード＋日付」ではその項目を除外
- 結果ゼロ: 情報メッセージを表示して停止

例外のログファイル保存や監視サービスへの通知はありません。

## 永続化と状態

このシステムは次を作成・保存しません。

- PDF
- XBRL ZIP
- CSV、JSON、Excel
- データベース
- ログファイル
- ユーザー設定

実行時の状態はStreamlitプロセス内のキャッシュとブラウザセッションに対応するSession Stateだけです。

## 配置・実行モデル

リポジトリにはDockerfile、Streamlit設定、サービス定義、GitHub Actions、クラウド配備設定がありません。確認できる実行モデルは、Python環境で次を実行するものです。

```powershell
python -m streamlit run app.py
```

外部公開する場合は、TLS終端、アクセス制御、プロセス監視、ログ収集、更新手順を配置先で別途設計する必要があります。

## `tdnet_get`との関係

```mermaid
flowchart TB
    TD[TDnet関連情報]

    subgraph GET2["tdnet_get2: 閲覧"]
        API2[非公式APIを都度参照]
        UI2[一覧・分類・資料リンク]
        API2 --> UI2
    end

    subgraph GET1["tdnet_get: 取得・蓄積・解析"]
        DL[公式一覧からPDF・XBRL取得]
        STORE[Google Drive / tdnet-viewer]
        ANALYZE[PDF検索・XBRL分析]
        DL --> STORE
        DL --> ANALYZE
    end

    TD --> API2
    TD --> DL
```

両リポジトリ間にPython import、ファイル受け渡し、API呼び出し、ワークフロー連携はありません。`tdnet_get2`は`tdnet_get`の代替バッチではなく、保存を必要としない一覧閲覧用の独立アプリです。

## 外部依存と可用性

| 依存先 | 用途 | 障害時の影響 |
|---|---|---|
| 非公式TDnet WEB-API | 一覧JSONの取得 | 新しい検索を実行できない |
| 開示資料のリンク先 | PDF等の閲覧 | 一覧は表示できても資料を開けない |
| Streamlit | Web UIと状態管理 | アプリを起動できない |
| requests | HTTPS通信 | APIを呼び出せない |
| pandas | HTML表の構築 | 結果表を生成できない |

非公式APIの仕様変更や停止は、アプリ側の変更が必要になる可能性があります。

## セキュリティ上の境界

- 現行コードに認証・認可はありません。
- APIキーやSecretsは不要です。
- APIから取得した文字列をHTMLへ埋め込み、HTMLエスケープを無効にしています。
- `document_url`をリンクの`href`へ直接埋め込んでいます。
- 証券コード入力をURLパスへ直接連結しています。

ローカル利用を超えて公開する場合は、入力検証、URLエンコード、出力エスケープ、許可するリンク先の検証、アクセス制御を検討してください。
