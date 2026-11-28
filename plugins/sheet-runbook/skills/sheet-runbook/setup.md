# スプレッドシートを読み書きできるようにする

AI が Google スプレッドシートを読めない、または読めても書けないときに、依頼者に案内する手順。つなぐ操作（ログイン、許可、設定の変更）は依頼者が行う。AI は、依頼者に結果を聞くか、シートを読んでみて、つながったかを確かめる。

案内は、AI が動いている道具の節だけを使う。どちらの道具でも、まず A（設定ファイルを変えずに済む方法）を勧め、使えないときに B を案内する。B は、Google Cloud で OAuth のクライアントを作るので手間がかかる。会社の Google アカウントで作るときは、組織の決まりを管理者に確かめてもらう。

## Claude Code

### A. claude.ai のコネクタ

1. ブラウザで claude.ai の Customize → Connectors（`https://claude.ai/customize/connectors`）を開き、Google のコネクタを追加して認証する。書き込むには、Sheets を編集できるコネクタが要る（2026-11 時点の名前は「Google Docs, Sheets, and Slides」）。「Google Drive」のコネクタは、スプレッドシートを読めるが編集できない。Team・Enterprise のプランでは、組織の管理者しかコネクタを追加できない。
2. Claude Code に、claude.ai のアカウントでログインする（`/login`）。次のどれかが有効だと、claude.ai のコネクタは Claude Code に出てこない: 環境変数の `ANTHROPIC_API_KEY`・`ANTHROPIC_AUTH_TOKEN`、設定の `apiKeyHelper`、`claude setup-token` で作った `CLAUDE_CODE_OAUTH_TOKEN`、Bedrock などのほかのプロバイダ。
3. 新しいセッションを始め、`/mcp` でコネクタが出ているかを見る。一度も認証していないコネクタは「Show unused connectors」の下に畳まれている。出てこなければ、`/status` で今の認証方式を見る。

出典: https://code.claude.com/docs/en/mcp （claude.ai のコネクタを使う節）、https://support.claude.com/en/articles/10166901-use-google-workspace-connectors

Claude Code から Sheets に書き込めることは、上の docs には書かれていない。作者の手元のデスクトップ版の Claude Code では、claude.ai のコネクタでセルの読み書きと batchUpdate ができた（2026-11）。

### B. workspace-mcp を登録する

下の「workspace-mcp の準備」の 1〜3 を済ませてから、ターミナルで次を実行する。`<…>` は自分の場所に読み替える。

```bash
claude mcp add google-workspace -s user -e GOOGLE_CLIENT_SECRET_PATH=<client_secret.json の場所> -e WORKSPACE_MCP_CREDENTIALS_DIR=<認証の保存先> -- uvx workspace-mcp@2.4.1 --single-user --permissions drive:readonly sheets:full
```

名前（`google-workspace`）を `-e` より前に書く。`-s user` で、どのプロジェクトでも使える。登録したら新しいセッションを始め、準備の 4 に進む。

## Codex

### A. ChatGPT の Google Drive アプリ

ChatGPT では、ドキュメント・スプレッドシート・スライドの操作は Google Drive のアプリにまとまっている。Codex CLI では `/plugins` でプラグインを探して入れ、`/apps` でアプリ（コネクタ）を探せる。入れたら新しいセッションで使う。IDE の拡張機能はプラグインに対応していない。ファイルを変えるには Google 側の権限が要り、組織の管理者がアプリを有効にする必要があることもある。

出典: https://learn.chatgpt.com/docs/plugins 、https://learn.chatgpt.com/docs/developer-commands?surface=cli 、https://help.openai.com/en/articles/10929079-google-drive-app-and-setup-in-chatgpt

Codex から Google Drive のアプリでスプレッドシートに書き込めるかは、まだ確かめていない。つないだら、手順書を作る前に、新しいスプレッドシートを作って書けるかを試す。書けなければ B を使う。

### B. workspace-mcp を登録する

下の「workspace-mcp の準備」の 1〜3 を済ませてから、ターミナルで次を実行する。

```bash
codex mcp add google-workspace --env GOOGLE_CLIENT_SECRET_PATH=<client_secret.json の場所> --env WORKSPACE_MCP_CREDENTIALS_DIR=<認証の保存先> -- uvx workspace-mcp@2.4.1 --single-user --permissions drive:readonly sheets:full
```

設定は `~/.codex/config.toml` の `[mcp_servers.google-workspace]` に入り、Codex CLI・ChatGPT のデスクトップ版の Codex・IDE の拡張機能で共有される。消さずに止めるときは、その節に `enabled = false` と書く。登録したら新しいセッションを始め、準備の 4 に進む。

出典: https://learn.chatgpt.com/docs/extend/mcp?surface=cli 、`codex mcp add --help`（codex-cli 0.169.0）

## workspace-mcp の準備（Claude Code・Codex 共通）

workspace-mcp は、Google Workspace を扱う第三者の MCP サーバー（https://github.com/taylorwilsdon/google_workspace_mcp ）。ここでは、作者が確かめた 2.4.1 に版を固定している。`uvx` を使うので、uv が要る。

1. Google Cloud のプロジェクトで、Google Sheets API と Google Drive API を有効にする。
2. 「認証情報」で OAuth クライアント ID を作る。アプリケーションの種類は「デスクトップ アプリ」。同意画面の設定を求められたら、画面に沿って済ませる。作ったクライアントの JSON をダウンロードする。
3. JSON を、リポジトリの外の、自分だけが読める場所に置く（例: `~/.config/workspace-mcp/client_secret.json`）。認証の保存先も、同じように自分だけの場所にする（例: `~/.config/workspace-mcp/credentials`）。どちらも秘密の情報なので、commit せず、チャットに中身を貼らない。
4. AI に、スプレッドシートを 1 つ読むよう頼む。初めて使うときは、ブラウザで Google の許可の画面が開くので、依頼者が許可する（手元の 8000 番ポートで結果を受け取る）。許可の結果は 3 の保存先に残る。

`--permissions drive:readonly sheets:full` は、スプレッドシートの読み書きと、ドライブの読み取りだけを許す。ドライブに書く権限は無いので、ファイルの複製・移動・削除はできない。手順書の雛形は、複製ではなく `layout.json` で作る。

出典: workspace-mcp 2.4.1 の README（https://github.com/taylorwilsdon/google_workspace_mcp/blob/v2.4.1/README.md ）、`uvx workspace-mcp@2.4.1 --help`、2.4.1 のソース（`auth/permissions.py`）
