# Graphics text survey

All findings below are **verified** by unpacking all 904 `VRAM` packs (4,861 TIMs; 3,962 unique by CLUT+pixels) from
`DATA00.DAT`, visually inspecting 100% of non-trivial tiles via contact sheets across 5 read-only visual-QA sweeps plus
direct inspection of boot/title/memcard/options/credits/trailer sheets, and touring the opening movie / title / load /
convert screens in PCSX-Redux (`work/recon/tour1..tour10`).

Per **D3** (Credits: English) and **D5** (Graphics text: translate titles, menus, banners, and cards; original Japanese
logo stays only if there is no official English version), every category below is in scope unless noted.

## Format summary
- Every 2D graphic asset is an uncompressed PS1 `.TIM` (4bpp or 8bpp) inside a `VRAM` container (`docs/re/archives.md`).
- Some TIMs omit their own CLUT (`has_clut == 0`) and reuse a CLUT uploaded by an earlier TIM in the same `VRAM` pack;
  always preserve palette indices and verify every palette/highlight state in-game.
- Many VRAM packs are duplicated across sectors (`xN` copies); Phase 6/7 redraws MUST patch every identical copy in
  `DATA00.DAT` (track by TIM content hash in `tools/gfx.py`).
- Re-importing enlarged TIMs or `VRAM` packs is supported cleanly by updating the `VRAM` offset table and the caller
  script's `DataRef` (`docs/re/archives.md`).

---

## 1. Core game UI, title, menus, and system screens (HIGH PRIORITY)

| Screen / Element | VRAM sector(s) | Tile indices & sizes | Japanese text | Notes |
|---|---|---|---|---|
| **Title screen** | `s5509` | `_3, _4, _6, _7, _8` (96×16), `_42` (104×16) | `はじめから`, `つづきから`, `データロード`, `おまけ`, `オプション`, `©瀬口 たかひろ` | Main logo `Catch!` (`_5`) is English; animated subtitle `〜気持ちセンセーション〜` (`_10..21`, 12× 32×32) is part of the Japanese logo (no official EN logo per D5 — keep logo or redraw per style). `PANDORA MAX SERIES Vol.4` (`_0..1`) and `©PANDORA BOX` (`_2`) are already English. |
| **Game Over (global UI)** | `s65135` | `_10` (208×48), `_11` (64×24) | `GAME OVER / またチャレンジしてね♥`, UI arrow/label (`_11`) | Loaded at boot by `0x80185470`. |
| **Save / Load screen** | `s24396` | `_5, _11` (80×40), `_13, _14` (80×40), `_16` (88×16) | `差込口1 / 差込口2` (normal + alt), `はい / いいえ` (both states), `エンディング` | `SAVE`/`LOAD`/`TIME`/`NO.` already English. `_11/_13/_14` share CLUT from earlier TIM. |
| **Options screen** | `s62348` | `_0` (80×16), `_3` (56×16), `_4` (56×16), `_8` (96×16), `_11` (32×16), `_12` (64×16), `_13` (96×16) | `BGM音量`, `SE音量`, `ボイス`, `メッセージ速度`, `決定`, `振動設定`, `選択肢色変更` | Clean white-on-dark labels. |
| **Name Entry screen** | `s57273` | `_0..3` (32×16), `_5..8` (144×48), `_19, _20` (200×104) | `カナ`/`かな`/`英数`/`漢字` tabs; button guide bars (`[○]:入力 [×]:削除`, `L1 R1:カーソル移動`, `[SELECT]:デフォルト`, `[△]:戻る/変換`, `L2 R2:文字種変更`, `[START]:決定`); `主人公の名前を入力してください。`; `入力された名前は無効です。正しく入力してください。` | Coordinate with Phase 5 English name-entry plan. |
| **Data Convert UI** | `s57321` | `_1, _6` (64×24), `_3` (80×40), `_21, _22` (64×32) | `コンバート`, `達成度上昇`, `はい / いいえ`, `差込口1 / 差込口2` (2 states) | Prompt text itself is font-rendered. |
| **Town & School Maps** | `s25004` (Town), `s25106` (1F), `s25232` (2F), `s25357` (3F), `s25481` (4F) | ~55 tiles (56×16 to 112×24) | Town: `鎌谷市`, `紫明院学園`, `自分の家`, `駅前`, `公園`, `図書館`, `あと ヵ所`. School 1F–4F: `学園 1F..4F`, `別の階へ`, `1Fへ..4Fへ`, `屋上へ`, `グラウンド`, `玄関`, `学園長室`, `講堂`, `職員室`, `生徒指導室`, `体育館`, `保健室`, `正門`, `図書室`, `視聴覚室`, `生徒会室`, `美術室`, `あと ヵ所` | Note: `あと ヵ所` and floor buttons repeat across `s25004..s25481` — patch all copies! |

---

## 2. Main story cards, captions, episodes, endings, and credits

| Screen / Element | VRAM sector(s) | Tile count / indices | Japanese text | Notes |
|---|---|---|---|---|
| **Scene caption cards** | `s34892`, `s34897`, `s34946`, `s34947`, `s34966`, `s34968`, `s34975`, `s34978`, `s35022`, `s35023`, `s61185_50` | 11 tiles (64×32 to 256×32) | `某年 2月`, `翌 朝`, `・・・その夜`, `翌日の放課後`, `そして・・・放課後`, `そして・・・数十分後`, `その頃、生徒会室では・・・`, `翌日、それは起こった。`, `～end～`, `そして・・・ある日曜日`, `数十分後` | Transition cards between scenes. |
| **Intermission / CG cards** | `s19385_0`, `s20913_0`, `s33835_0` | 3 tiles | `「・・・・。」`, `しばらくお待ちください。`, `Guardian Saga / レジェンド・オブ・オラクル` | Full-screen cards & side-story title logo. |
| **7 Episode title cards** | `s35089`, `s35093`, `s35097`, `s35101`, `s35105`, `s35109`, `s35113` | 7 tiles (200×80) | `第一話 嘆きの迷宮`, `第二話 奈落に咲く花`, `第三話 深き森に眠れ`, `第四話 少女人形`, `第五話 銀輪の娘`, `第六話 闇に這う虫`, `第七話 輪廻の獲物` | *Seven Mysteries* / side-story episode cards. |
| **Ending cards** | `s35032`, `s35035`, `s35038`, `s35042` | 4 tiles (136×64 to 200×64) | `ある受験生の1日 ～完～`, `ある受験生の朝 ～完～`, `はじまりはフェアリーテール ～完～`, `レジェンド オブ オラクル ～完～` | Side-story / gaiden endings. |
| **Ending Staff Roll / Credits** | `s24428`, `s24475`, `s24517`, `s24567`, `s24622`, `s24680`, `s24692`, `s24726`, `s24765`, `s24807` | ~65 text tiles across 10 VRAM packs | Full cast (`声の出演`, character + VA names) and staff credits (`メインプログラム`, `プログラム`, `ゲームデザイン`, `シナリオ`, `キャラクターデザイン・原画`, ..., `オープニングテーマ`, `サウンド`, `デバッグ`, `スペシャルサンクス`, `ディレクション`, `プロデュース`, `製作著作 株式会社パンドラボックス`) | **In scope per D3** ("Credits: English"). Clean white-on-black / outlined cards. |
| **Demo end notice** | `s35117` | `_1` (64×24), `_2` (256×80) | `体験版で遊べるのはここまでです。あとは、製品版をお楽しみに！` | Leftover trial-version screen; verify if reachable in retail. |

---

## 3. Minigames & Omake (Extras) menus

| Mode | VRAM sector(s) | Tile count / indices | Japanese text |
|---|---|---|---|
| **Omake main menu** | `s25740`, `s25700` | `s25740`: 12 tiles (6 active/sepia pairs, 80×80); `s25700`: 5 tooltips (104×48) | `きゃっちる / チルちゃん、釣りに行くの巻`, `外伝`, `グラフィック鑑賞`, `写真館`, `GAL's Room / おんなのこのお部屋`, `予告`; 5 unlock-condition tooltips (`s25700_0..4`). |
| **Gaiden (Side Stories) menu** | `s25614` | `_2..9` (4 active/sepia pairs, 80×80) | `はじまりはフェアリーテール`, `レジェンド オブ オラクル`, `ある受験生の一日`, `七不思議`. |
| **Graphic Gallery UI** | `s38809` | 8 tiles (`_0, _1, _7, _11, _17, _19, _20, _21`) | `グラフィック鑑賞`, `一枚絵`, `ちびキャラ`, `設定資料`, `表情集`, `？？？`, `達成率 ％`, `[□]アイコン消去 [×]戻る`. (Note: `s37862..s38348` are scanned pencil concept-art sketches with tiny handwritten artist notes — verify visibility/scope in Phase 6.) |
| **Sound Test** | `s59104` | `_0` (320×224), `_8..11, _17` (5 tracklist sheets, 57 BGM titles) | `サウンドテスト` + all 57 BGM track titles rendered as TIM images! |
| **Photo Studio (`写真館`)** | `s59953` | 9 tiles (`_13..17, _19..21, _25`) | `写真館`, `写真リスト`, `写真を撮る / 写真を見る / 写真を捨てる / 説明を聞く / 写真館を出る`, `捨てますか？ / 捨てる / 捨てない`, `これでよろしいですか？ / OK / 背景を替える / 人物を替える`, control prompts. |
| **GAL's ROOM / CD Swap UI** | `s28537` | 7 tiles (`_1, _14, _16, _18, _22, _25, _26`) | `GAL's ROOM ・おんなのこのお部屋・` + 6 CD check / unlock notice cards (`Catch!` and *Rubbish Blazon* disc prompts). |
| **Minigame Menu** | `s58423` | `_0..2, _4..6` (6 tiles, 80×80) | `ミニゲームメニュー`, `クイズ`, `フォーサイト`, `レインボーピーク`, `障害物競走`, `？？？`. |
| **Quiz Minigame** | `s39077` | ~38 tiles (`_12, _15..17, _19..23, _27, _29, _38..42, _44..45, _47..66`) | `クイズ`, `ノーマル`, `タイムアタック`, `時計`, `ジャンルセレクト`, `選択肢`, `2択 3択 4択`, `ハート`, `第 問`, `/ 問中`, `正解！`, `不正解`, `勝ちっ!`, `負け～・・・`, `あなたの番です`, 18 genre buttons (`ゲーム/ホビー` .. `ランダム`). |
| **Foresight Minigame** | `s60452_19`, `s60532_17..21` | 6 tiles | `フォーサイト`, `ノーマル`, `トランス`, `リメインズ`, `？？？`, `負け～・・・`. |
| **Obstacle Race Minigame** | `s3488_9`, `s3670_4..6`, `s3705_12,15,16` | 7 tiles | `障害物競走`, `いちについて～`, `よ～～～～い・・・`, `すたぁとっ!!`, `ごぉ～るっ!`, `勝ちっ!`, `負け～・・・`. |
| **Rainbow Peak Minigame** | `s3959_1..3,5..7` | 6 tiles | `レインボーピーク`, `勝負数`, `レーン数`, `5本 6本 7本`, `決定 / 戻る`. |
| **Placement / Room Minigame** | `s29862_7,15,16` | 3 tiles | `秒`, `げ～むすたぁとっ！`, `正しい配置です。`. |
| **Picture Diary (`えにっき`)** | `s36341_7` | 1 tile (200×88) | `えにっき`. |

---

## 4. Pandora MAX Information, Strategy Guides, 4-Koma, *Gocha-Chiru!*, and Trailers

| Content | VRAM sector(s) | Approx. text tiles | Summary |
|---|---|---|---|
| **Information / Hint Corner menus** | `s5294`, `s5379` | 20 tiles | `Catch! インフォメーション`, `パンドラ MAX ヒントコーナー`, `おたよりコーナー`, `募集告知`, `イラストギャラリー`, `応募の決まり`, Vol. 1–3 guide buttons, lock popup (`P★M攻略本`). |
| **Vol. 1 *DKG* Strategy Guide** | `s62430`, `s62454`, `s62479`, `s62514`, `s62564`, `s62597` | ~155 tiles | Ending list (25 titles + 73 condition lines) & Rare item list (20 items + 41 acquisition lines). |
| **Vol. 2 *Shisha no Yobu Yakata* Q&A** | `s62903`, `s62944`, `s62980`, `s63018`, `s63053`, `s63092..s63402` | ~162 tiles | Q&A banner, Q1–Q48 question strips (107 tiles), and 11 answer-paragraph packs (53 tiles). |
| **Vol. 3 *Rubbish Blazon* Strategy Guide** | `s62644`, `s62716`, `s62733`, `s62770`, `s62826` | ~125 tiles | Rare items, weapon synthesis rules/examples, girl events, and combo skills/magic tables. |
| **Illustration-gallery postcards** | `s63478`, `s63541`, `s63604`, `s63663` | 19 pictures (80×255 / 80×228) + Grand Prize badge (`_00`, 8×216) | Readers' fan art, each stored in pieces (`tools/gfx_koma.py`), some with handwritten Japanese, plus the `大賞` (Grand Prize) gold rosette badge (`63478_00` and copies `63541_00`, `63604_00`, `63663_00`). `63478_02` has three pencilled notes, redrawn from a best guess at the handwriting. The small notes on `63541_05`, `63541_07` and `63604_04` are too blurred to read beyond `直樹さん` and `MAX`: their English is written from the staff's caption for the card (D14), and the name seal on `63541_06` is initials. No Japanese to read: `63478_04`, `_05`, `_07`, `63541_02` (its yellow note is scribble), `63604_02`, `_06`, `63663_03`. |
| ***Gocha-Chiru!* (`きゃっちる`) bonus cartoon** | `s679`, `s744`, `s917..s2191` | ~55 tiles | `ごちゃちる` logo, `チルちゃん、釣りに行くの巻`, `おしまい`, and comic SFX/bubbles (`すく`, `がぶり`, `ぼて`, `ざっぽ`, `びょん`, `みずたまり`, etc.). |
| **Trailer menu thumbnails** | `s58987_12..17,25` | 7 tiles (60×88) | Preview cards for Vol. 1–3, *Risutora*, *Yami no Sanagi*, *ONI Zero*, *Gochachiru*. |
| **Trailers (6 games)** | *DKG*: `s26396..s27007`<br>*Shisha*: `s61843..s62324`<br>*Rubbish Blazon*: `s2369..s3129`, `s27874..s28212`<br>*Gochachiru*: `s27043..s27778`<br>*ONI Zero*: `s3153..s3398`<br>*Risutora no Asa*: `s4177..s4736`<br>*Yami no Sanagi*: `s62324..s62422` | ~260 tiles total | Captions, calligraphy banners, character bio cards, prices (`1,980円`), and logos across all Omake promo trailers. |

---

## 5. Environmental / Background Signs & FMV (`CATCHOP.STR`)

| Asset | Source | Details |
|---|---|---|
| **In-game environmental signs** | `s15602_0` (bulletin board), `s16216_0`/`s37325_0`/`s61353_0,2,3`/`s64027_2` (`市立図書館`), `s16292_0`/`s60721_0,3,62,63`/`s60839_3`/`s63691_43`/`s63795_26` (`加毛利駅`), `s60006_0`/`s61493_0,2` (school gate plaque), `s28959_0` (`竹取物語` 3D book), `s18399_0`/`s21939_0`/`s23673_0`/`s23889_0` (`岩清水` gym shirt nametag), `s35048_0` (park archway) | Photorealistic/background environmental props and signs. Notably `s60721_62/63` (`加毛` + `利駅`) is a separate foreground sign overlay; others are embedded in background photos/CGs. |
| **Opening FMV (`CATCHOP.STR`)** | `work/disc/tree/CATCHOP.STR` (1,464 frames, 320×240, 2336 B/sector) | Burnt-in Japanese song credits card (frames ~1..150), title logo (`Catch! 〜気持ちセンセーション〜`), and Japanese lyric subtitles along the bottom of the sung OP. Note `patchaudit.py` 16 MB carry limit on re-encoded STR vs runtime subtitle overlay (decide in Phase 6/7). |
| **Company Logo FMV (`PANDORA.STR`)** | `work/disc/tree/PANDORA.STR` (195 frames, 320×240) | English only (`PANDORA BOX CREATIVE OFFICE`) — no changes needed. |
