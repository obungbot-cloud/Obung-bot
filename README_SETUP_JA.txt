ObungBot 再構築版 - セットアップ

重要
- このZIPは既存リポジトリを上書きする前の新しい土台です。
- いまのスクリーンショットだけでは旧ファイルの内部コードは読めないため、既存DBとの完全互換性は保証できません。
- 本物のDiscord Bot Token、OAuth Secret、SESSION_SECRETはGitHubに絶対にアップロードしないでください。
- web/index.htmlは画面の初期版です。管理者ログインと実操作APIはまだ未接続です。

GitHubへ
1. ZIPを展開。
2. 中のファイル・フォルダをリポジトリ直下にアップロード。
3. requirements.txtと各.pyを含めてコミット。

FadeHostへ
1. Python 3.13で実行。
2. Install command: pip install -r requirements.txt
3. Start command: python main.py
4. Environment VariablesにDISCORD_TOKEN、APPLICATION_ID、ADMIN_ROLE_ID、VERIFIED_ROLE_ID、GUILD_IDを設定。
5. Discord Developer PortalでServer Members IntentとMessage Content Intentを有効化。
6. Botに必要な権限（Manage Roles, Moderate Members, Kick Members, Ban Members, Manage Messages, Manage Channels, View Channels, Send Messages, Read Message History）を付与。
7. Botロールを付与対象ロールより上に配置。

注意
- この版はDiscord Bot本体の再構築用スターターです。ダッシュボードはまだデモ画面です。
- Discord OAuth2のログイン、サーバー側管理者検証、API操作、ログ画面、Embed builder、AutoMod設定UI等は次の開発工程です。
- 既存のobungbot.dbをそのまま置き換えないでください。先にバックアップしてください。
