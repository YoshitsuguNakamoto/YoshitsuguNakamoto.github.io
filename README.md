# プロフィールページ：Google に出す・Instagram から自動更新する

## しくみ

```
Instagram（公式 API）
   │  毎朝 6 時に GitHub が自動で読みにいく（update.yml）
   ▼
posts.json  … 投稿の一覧（シリーズ分け・題名は手で直せる）
   │  build.py が組み立てる
   ▼
index.html  … GitHub Pages で公開 → Google に載る
```

- 新しい投稿：自動で一番上に追加されます。シリーズは仮で判定されます（「Age at initial exam」があれば症例、論文の年号や RCT があればエビデンス、それ以外はメカニクス）。題名はキャプションの 1 行目です。仮のものには posts.json で `"auto": true` が付きます。
- 先生が posts.json で直したシリーズや題名は、次の更新でも消えません。
- キャプションのない投稿は載せません。Instagram で消した投稿は、ページからも外れます。
- 新しいリールは Instagram の表紙をそのまま使います（先生が作った表紙と同じものです）。

## 先生にお願いする準備（1 回だけ）

アカウント作成・パスワード・ログインは先生ご本人でお願いします。

### 1. GitHub（無料）
1. https://github.com でアカウントを作る
2. 新しいリポジトリを作る（Public）。名前の例：`profile`
3. このフォルダ（`共通/profile_site`）の中身を全部アップロードする（`.github` フォルダも含める）
4. Settings → Pages → Source を「Deploy from a branch」、Branch を `main` / `(root)` にして保存
5. 数分で `https://（ユーザー名）.github.io/profile/` が公開されます
6. Settings → Secrets and variables → Actions → **Variables** に `SITE_URL` = 上の URL を登録

### 2. Instagram の公式 API の鍵（トークン）
1. https://developers.facebook.com で Meta の開発者登録をし、アプリを作る（種類は「ビジネス」）
2. 製品に「Instagram」を追加し、「Instagram ログインによる API 設定」を開く
3. 自分の Instagram アカウント（@yoshitsugu_nakamoto_phd_ortho）を追加して、アクセストークンを発行する
   - アカウントはプロアカウント（クリエイターまたはビジネス）である必要があります。インサイトが見えているので、すでにそうなっているはずです
4. GitHub の Settings → Secrets and variables → Actions → **Secrets** に `IG_TOKEN` として貼る

トークンは 60 日で切れます。自動で延長させたい場合は、GitHub の個人用アクセストークン（Fine-grained、このリポジトリの Secrets に書き込める権限）を作り、`GH_PAT` という名前で Secrets に登録してください。登録しない場合は、60 日ごとに 2-3 の手順でトークンを貼り直します。

### 3. Google に知らせる
1. https://search.google.com/search-console にページの URL を登録する
2. 「サイトマップ」に `sitemap.xml` を送信する
3. 数日〜数週間で検索に出るようになります
4. 医院サイト（nakamoto-kyosei.com）からこのページにリンクを張ってもらうと、早く・上に出やすくなります

### 4. Instagram のプロフィール欄
- リンク欄に GitHub Pages の URL を貼る
- 英語で開かせたい場合は URL の最後に `#en` を付けると、言語選択を飛ばして英語で開きます

## 手で直したいとき

- シリーズを変える：posts.json の該当投稿の `"series"` を `c`（症例）/ `m`（メカニクス）/ `e`（エビデンス）に
- 題名を変える：`"title_ja"` / `"title_en"`
- 載せたくない：`"hide": true`
- 直したら、GitHub 上で posts.json を編集して保存 → Actions の「Update from Instagram」→「Run workflow」で反映

## 手元で確かめる

```bash
python3 build.py
```
