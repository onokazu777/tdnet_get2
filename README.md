# tdnet_get2

TDnetの適時開示情報を、日付または証券コードで検索・閲覧するStreamlitアプリです。

データは「[東証TDnet WEB-API（非公式）by Yanoshin](https://webapi.yanoshin.jp/edinet/)」から実行時に取得します。このリポジトリ自身はTDnetのPDF・XBRL・検索結果を保存せず、取得した一覧をタイトルによって分類し、開示資料へのリンクをブラウザに表示します。

> このアプリおよび利用先のWEB-APIは東京証券取引所の公式サービスではありません。開示資料はリンク先の提供元で確認し、投資判断は利用者自身の責任で行ってください。

## 主な機能

- 指定日または日付範囲による検索
- 最新の適時開示一覧の取得
- 1つまたは複数の証券コードによる検索
- 証券コードと日付範囲を組み合わせた絞り込み
- タイトルのキーワードによる9分類
  - 訂正
  - 決算短信
  - 業績予想・修正
  - 配当
  - 自己株式
  - 人事
  - M&A・組織再編
  - 新株・資金調達
  - その他
- 公開日時、証券コード、企業名、タイトル、分類、XBRL有無、市場の一覧表示
- 開示資料を別タブで開くリンク
- API結果の120秒キャッシュ

## `tdnet_get`との違い

このリポジトリと[`onokazu777/tdnet_get`](https://github.com/onokazu777/tdnet_get)は、TDnet情報を扱う目的は共通していますが、処理と保存範囲が異なります。

| 項目 | `tdnet_get2` | `tdnet_get` |
|---|---|---|
| 主目的 | 適時開示一覧をその場で検索・閲覧 | 適時開示資料を取得・蓄積・解析・公開 |
| データ取得元 | やのしん提供の非公式TDnet WEB-API | TDnetの一覧HTML、PDF、XBRL ZIP |
| 実行方式 | Streamlit画面からオンデマンド取得 | GitHub Actionsの日次処理とローカル補助処理 |
| 永続保存 | なし | Google Drive、`tdnet-viewer`リポジトリ |
| PDF本文検索 | なし | あり |
| XBRL解析 | なし。XBRL有無だけ表示 | あり。Excel・公開JSONを生成 |
| 株価指標 | なし | Yahoo Financeから取得 |
| 認証情報 | 現行実装では不要 | Google Drive・GitHub用Secretsを使用 |

`tdnet_get2`は`tdnet_get`の生成物を読み込まず、コード上の直接的な依存関係もありません。軽量な一覧確認には`tdnet_get2`、資料の長期保存、PDF全文検索、XBRL財務分析には`tdnet_get`を使います。

## 構成

```text
tdnet_get2/
├─ app.py                  Streamlit画面、検索制御、一覧表示
├─ api_client.py           非公式TDnet WEB-APIクライアント
├─ document_classifier.py  タイトルによる書類分類
├─ requirements.txt        Python依存ライブラリ
├─ .gitignore
├─ README.md
└─ docs/
   ├─ system-architecture.md
   ├─ data-flow.md
   ├─ programs.md
   └─ operations.md
```

## 必要環境

- Python 3.10以降
  - `date | None`形式の型注釈を使用するため、Python 3.9以前では実行できません。
- インターネット接続
- 非公式TDnet WEB-APIおよび開示資料の配信先へ接続できること

依存ライブラリは次の3つです。

- Streamlit
- requests
- pandas

バージョンは`requirements.txt`で固定されていません。

## セットアップ

PowerShellでリポジトリのディレクトリを開き、仮想環境を作成します。

```powershell
cd "C:\Users\onok\Desktop\開発\tdnet_get2"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

PowerShellの実行ポリシーにより仮想環境を有効化できない場合は、仮想環境のPythonを直接使用できます。

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 起動

```powershell
python -m streamlit run app.py
```

仮想環境を有効化していない場合:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

起動後、通常はブラウザで`http://localhost:8501`を開きます。終了するには起動したターミナルで`Ctrl+C`を押します。

## 使い方

1. サイドバーの「検索方法」を選びます。
2. 必要に応じて証券コード、開始日、終了日を入力します。
3. 表示する書類種別を選びます。
4. 「検索」を押します。
5. 結果表のタイトルを押して開示資料を開きます。

複数の証券コードは、例として`7203-9984`のようにハイフンで区切ります。英字を含む証券コードもAPI仕様上は指定できます。

初回表示では「日付指定」が選択され、当日分を自動取得します。検索結果はStreamlitのセッション内に保持され、同一条件のAPI応答は120秒キャッシュされます。

## 取得件数と検索上の制約

- 非公式APIの既定・最大取得件数として、コードでは1リクエスト300件を上限にしています。
- 「最新一覧」と「証券コード」は、画面の取得件数スライダーで10～300件を指定します。
- 「日付指定」の単日は最大300件です。
- 日付範囲は1日ずつ最大300件取得して結合します。したがって、1日に300件を超える開示がある場合、その日の全件取得は保証されません。
- 日付範囲では画面上の取得件数ではなく、各日300件が使われます。
- 「証券コード＋日付」は、まず指定コードの最新最大300件を取得し、その結果を公開日で絞り込みます。APIに対してコードと日付を同時指定しているわけではないため、古い開示が最新300件の外にある場合は表示されません。
- 開始日が終了日より後の場合、結果は空になります。画面上で日付順の検証メッセージは表示されません。
- 分類はタイトルの単純な部分一致です。開示内容を解析した分類ではありません。

詳細は[データフロー](docs/data-flow.md)を参照してください。

## ドキュメント

- [システム構成](docs/system-architecture.md)
- [データフローと入出力](docs/data-flow.md)
- [プログラム一覧](docs/programs.md)
- [運用・障害対応](docs/operations.md)

## 開発・確認

このリポジトリには、現時点で自動テスト、リンター設定、型チェック設定、CI/CDワークフローはありません。変更後は少なくとも次を手動確認してください。

```powershell
python -m compileall app.py api_client.py document_classifier.py
python -m streamlit run app.py
```

画面では4つの検索方法、分類フィルタ、資料リンク、APIエラー時の表示を確認します。

## セキュリティとデータの扱い

- 現行実装はAPIキー、パスワード、トークンを使用しません。
- `.env`と`.streamlit/secrets.toml`はGit管理対象外です。将来認証情報を追加する場合もコードやMarkdownへ記載しないでください。
- 表は`unsafe_allow_html=True`で描画し、API由来の企業名・タイトル・URL等をHTMLへ組み込んでいます。信頼できないAPI応答を扱う場合は、HTMLエスケープやURL検証を追加する必要があります。
- アプリは取得した一覧をファイルやデータベースへ保存しません。ただし、Streamlitのプロセスメモリ内にセッション状態と120秒キャッシュを保持します。

## 外部サービス

- 非公式TDnet WEB-API: https://webapi.yanoshin.jp/edinet/
- APIベースURL: `https://webapi.yanoshin.jp/webapi/tdnet/list/`
- 開示資料: APIの`document_url`から開く提供元リンク

外部サービスの停止、仕様変更、レート制限、リンク切れはこのリポジトリだけでは解決できません。
