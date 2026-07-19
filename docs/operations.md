# 運用・障害対応

## 運用の前提

`tdnet_get2`は常駐バッチや定期更新システムではありません。Streamlitプロセスを起動し、利用者が画面から検索したときに非公式TDnet WEB-APIへアクセスします。

現行リポジトリには次の運用機能がありません。

- 自動起動スクリプト
- Windowsタスクスケジューラ設定
- GitHub Actions
- Docker設定
- クラウド配備設定
- ヘルスチェック
- ログローテーション
- 監視・通知
- 認証・アクセス制御

この文書では、Windows上でローカル利用する手順を中心に説明します。

## 初回セットアップ

### 1. リポジトリへ移動

```powershell
cd "C:\Users\onok\Desktop\開発\tdnet_get2"
```

### 2. Pythonバージョン確認

```powershell
python --version
```

Python 3.10以降が必要です。`app.py`が`date | None`形式の型注釈を使用しています。

### 3. 仮想環境作成

```powershell
python -m venv .venv
```

### 4. 仮想環境有効化

```powershell
.\.venv\Scripts\Activate.ps1
```

実行ポリシーで拒否される場合は、仮想環境を有効化せず、以降の`python`を`.\.venv\Scripts\python.exe`へ置き換えます。

### 5. 依存ライブラリ導入

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

`requirements.txt`はバージョンを固定していません。再現性が必要な運用では、動作確認済み環境から別途ロックファイルを管理することを検討してください。

## 起動

仮想環境を有効化済みの場合:

```powershell
python -m streamlit run app.py
```

有効化していない場合:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Streamlitの通常の既定URL:

```text
http://localhost:8501
```

ブラウザが自動的に開かない場合はURLを手動で開きます。

## 停止

起動したPowerShellで`Ctrl+C`を押します。

ターミナルを閉じる前に停止操作を行い、プロセスが終了したことを確認してください。

## 通常の利用

1. アプリを起動します。
2. サイドバーで検索方法を選びます。
3. 必要な証券コードや日付を入力します。
4. 分類を選択します。
5. 「検索」を押します。
6. 件数と結果表を確認します。
7. タイトルリンクから開示資料を開きます。

初回表示では当日の日付指定検索を自動実行します。

## 検索結果の更新

同じ条件のAPI結果は120秒キャッシュされます。API側が更新されても、同一条件で直ちに再検索した場合は古いキャッシュが表示されることがあります。

対応方法:

1. 2分以上待って再検索する
2. Streamlit画面のキャッシュをクリアする
3. アプリプロセスを再起動する

検索条件や分類を変更しただけでは結果は更新されません。必ず「検索」を押します。

## 動作確認

### 構文確認

```powershell
python -m compileall app.py api_client.py document_classifier.py
```

この確認ではAPI通信や画面操作までは検証しません。

### API疎通確認

PowerShell:

```powershell
Invoke-RestMethod "https://webapi.yanoshin.jp/webapi/tdnet/list/recent.json?limit=1"
```

Pythonモジュール経由:

```powershell
python -c "import api_client; print(api_client.fetch_recent(limit=1))"
```

実データが返れば、DNS、HTTPS、JSON取得、基本抽出まで確認できます。

### 画面確認

起動後に次を確認します。

- 初回の当日検索が完了する
- 「最新一覧」で10件を指定して検索できる
- 「証券コード」で既知のコードを検索できる
- 複数コードをハイフン区切りで検索できる
- 「証券コード＋日付」で期間絞り込みできる
- 分類を選んで検索結果が絞り込まれる
- タイトルリンクが別タブで開く
- XBRL付き件数とバッジが表示される
- データがない条件で情報メッセージが表示される

## 更新手順

コードを更新する場合の基本手順:

1. 現在のアプリを停止
2. リポジトリの変更内容を確認
3. 仮想環境を有効化
4. `pip install -r requirements.txt`を再実行
5. 構文確認
6. アプリを起動
7. 4つの検索方法を手動確認

このリポジトリには自動テストとCIがないため、画面と実APIを使った確認が必要です。

## ログ

アプリ独自のファイルログはありません。確認先は起動したPowerShellの標準出力・標準エラーです。

API例外は画面にも次の形式で表示されます。

```text
API通信エラー: <例外メッセージ>
```

長期常駐させる場合は、プロセスマネージャーやホスティング環境側で標準出力を収集してください。

## よくある障害

### `No module named streamlit`

原因:

- 依存ライブラリをインストールしていない
- 別のPython環境で起動している

確認:

```powershell
python -m pip show streamlit
python -m streamlit version
```

対処:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

`streamlit run app.py`より`python -m streamlit run app.py`を使うと、インストール先と実行Pythonを揃えやすくなります。

### 仮想環境を有効化できない

PowerShellの実行ポリシーにより`Activate.ps1`が拒否される場合があります。

仮想環境のPythonを直接使います。

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### ポート8501を使用できない

別のStreamlitや他プロセスが使用中の可能性があります。別ポートで起動します。

```powershell
python -m streamlit run app.py --server.port 8502
```

開くURL:

```text
http://localhost:8502
```

### API通信エラーが表示される

考えられる原因:

- インターネット接続またはDNSの障害
- 非公式APIの停止・メンテナンス
- 30秒のタイムアウト
- HTTP 4xx/5xx
- APIがJSON以外を返した
- 証券コード入力にURLとして不適切な文字が含まれる
- プロキシやセキュリティソフトによる遮断

確認:

```powershell
Invoke-WebRequest "https://webapi.yanoshin.jp/edinet/"
Invoke-RestMethod "https://webapi.yanoshin.jp/webapi/tdnet/list/recent.json?limit=1"
```

ブラウザでも非公式APIの案内ページを開きます。

https://webapi.yanoshin.jp/edinet/

一時障害なら時間を置いて再検索します。クライアントには自動再試行がありません。

### 検索結果が0件になる

正常な場合:

- 土日・祝日や開示のない日
- 選択した分類に該当しない
- 指定コードに対象開示がない

入力・実装上の確認:

- 証券コードが正しいか
- 開始日が終了日以前か
- 「検索」を押したか
- 「証券コード＋日付」の対象が最新300件の範囲内か
- API案内ページやAPIのJSONで元データが存在するか

「証券コード＋日付」は指定コードの最新最大300件を取得してから日付で絞り込みます。古い期間はAPI上にデータがあっても0件になる場合があります。

### 日付範囲の件数が想定より少ない

日付範囲は1日ごとに最大300件を取得します。1日に300件を超える開示がある場合、超過分を取得するページネーションはありません。

また、API側の収録状況や同期遅延も確認します。

### 証券コードの表示が不完全

結果表は`company_code[:4]`を表示します。APIの`company_code`が5文字の場合、末尾が表示されません。検索自体の入力値とは別の表示上の制約です。

### 分類が期待と違う

分類は本文やXBRLを見ず、タイトルへの単純な部分一致で決まります。さらにルール順が優先順位です。

例:

- 「訂正」と「決算短信」を含む → `訂正`
- どの登録語も含まない → `その他`
- 英字キーワードは大文字小文字を区別

変更する場合は`document_classifier.py`の`CATEGORY_RULES`を編集し、分類名に対応する`app.py`のバッジCSSも確認します。

### 分類をすべて解除しても全件表示される

現行実装の仕様です。選択分類が空のときはフィルタ処理を実行しないため、全分類を表示します。

0件表示を期待する場合はコード変更が必要です。

### 条件を変えたのに結果が変わらない

「検索」を押していない可能性があります。入力ウィジェットの変更だけでは、Session Stateに保存済みの結果を再取得しません。

同一条件でAPI側の更新が見えない場合は120秒キャッシュも確認します。

### タイトルを押しても資料が開かない

考えられる原因:

- ブラウザのポップアップ・新規タブ制限
- APIの`document_url`が空
- リンク先の資料が削除・期限切れ
- 非公式APIのリダイレクト先またはTDnet側の障害
- ネットワークポリシーによる遮断

アプリは資料を保存していないため、リンク切れした資料をローカルから復元できません。長期保存が必要な用途には`tdnet_get`で保存したPDFを使用します。

### XBRLバッジはあるがXBRLを開けない

現行画面は`url_xbrl`の有無をバッジ表示するだけで、XBRL URLへのリンクを作りません。タイトルリンクは`document_url`です。

XBRLファイルの取得・分析は`tdnet_get`側の用途です。

### 表示が崩れる

結果表はpandasが生成したHTMLをStreamlitへ直接渡しています。APIデータ内の特殊文字や、Streamlit・pandasの更新によってHTML/CSSの見え方が変わる可能性があります。

確認:

1. ブラウザを`Ctrl+F5`で再読み込み
2. 別ブラウザで確認
3. ターミナルの例外確認
4. インストール済みバージョン確認

```powershell
python -m pip show streamlit pandas
```

## キャッシュの注意

キャッシュキーには検索方法、コード、開始日、終了日、取得件数が含まれます。分類選択は`_load_data()`の引数ではないため、APIキャッシュキーには含まれません。

分類変更後に「検索」を押すと、APIデータはキャッシュから取得できても、分類とフィルタは再実行されます。

## データ保存とバックアップ

このアプリにはバックアップ対象となる業務データがありません。検索結果、PDF、JSONを永続保存しないためです。

バックアップ対象はソースコードと、運用側で追加した設定だけです。`.env`や`.streamlit/secrets.toml`を将来使用する場合、それらはGit管理されないため、安全な別手段で管理します。

資料の長期保存が必要なら、`tdnet_get`のGoogle Drive保存経路を使用します。

## 認証情報

現行実装は認証情報を必要としません。

`.gitignore`には次が登録されています。

- `.env`
- `.streamlit/secrets.toml`

将来APIキー等を追加する場合は、コード、README、Issue、ログへ値を書かず、環境変数またはStreamlit Secretsで管理します。

## 外部公開時の追加対策

現行リポジトリだけでは安全なインターネット公開構成は完成しません。公開する場合は少なくとも次を検討します。

- Streamlitおよび依存ライブラリのバージョン固定
- HTTPS
- 必要に応じた認証・アクセス制御
- 証券コード入力の形式検証とURLエンコード
- API由来文字列のHTMLエスケープ
- `document_url`のスキーム・ホスト検証
- リクエスト頻度制限
- プロセス監視と自動再起動
- 標準出力の収集と保持
- ヘルスチェック
- 非公式API障害時の案内

特に現行表示は`unsafe_allow_html=True`と`escape=False`を使用し、API由来のタイトル、企業名、URL等をHTMLへ組み込みます。信頼境界を広げる前に出力処理を見直してください。

## 定期点検

ローカルで継続利用する場合、月1回程度または問題発生時に次を確認します。

- アプリが起動する
- 非公式API案内ページが閲覧できる
- 最新一覧が取得できる
- タイトルリンクが開く
- Pythonと依存ライブラリのサポート状況
- `pip`が既知の脆弱性を警告していないか
- GitHubリポジトリの変更内容

依存更新後は4つの検索方法とHTML表示を再確認します。

## `tdnet_get`との運用分担

| 必要な作業 | 使用するリポジトリ |
|---|---|
| 最新一覧をすぐ見る | `tdnet_get2` |
| 日付・コードで一覧を探す | `tdnet_get2` |
| 開示資料をリンクから一時閲覧 | `tdnet_get2` |
| PDFを長期保存 | `tdnet_get` |
| PDF本文のキーワード検索 | `tdnet_get` |
| XBRLを取得・財務分析 | `tdnet_get` |
| Google Driveへ蓄積 | `tdnet_get` |
| GitHub Pagesへ解析結果を公開 | `tdnet_get` |

`tdnet_get2`を停止しても`tdnet_get`の日次処理には影響しません。逆に、`tdnet_get`のGitHub Actionsや保存先が停止していても、非公式APIが利用可能なら`tdnet_get2`の検索は動作します。
