# Graphics text survey (phase 1)

Method: `gim.py scan` over IMAGE, CHARA, RF, SAVEDATA, DATA (3970 GIMs, 3600 unique) into `work/gim/`, contact sheets
in `work/sheets/`, read by three read-only subagents **at sheet scale, not zoomed** (so tiny lettering can be missed:
phase 8 is the backstop); OP movie frames via ffmpeg; title screen from the boot shot. Keys are `work/gim/<key>.gim`;
`work/gim/index.tsv` maps a key to its source file, offset and copies.

Status column: `todo` = redraw in English (D5), `keep` = stays.

| Keys | Source | What | Japanese | Status |
|---|---|---|---|---|
| 1783_6BB50 | UI/BRIEFING | panel headers, columns, tabs | 勝敗条件, マップコメント, 陣営名, 都市, 空基 ... 参戦陣営, 軍資金, 部隊上限, 生産上限, 同盟状態 | done |
| 1784_650 | UI/COMUITEX | yes/no buttons | はい, いいえ | done |
| 1784_1F170 | UI/COMUITEX | weapon spec sheet labels | 兵器名称, 兵器タイプ, 耐久度, 燃料, 索敵範囲 ... (~45 labels) | done |
| 1784_416A0 | UI/COMUITEX | role tags, panel titles | 対艦, 対空1, 対潜, 爆撃, 対地1, 兵器特性, 移動力 | done |
| 1786_4CA70, 1786_4E1D0 | UI/DOWNLOAD | yes/no buttons | はい, いいえ | done |
| 1787_63A0, 1787_1A750, 1787_2FC70 | UI/FORMUNIT | column tabs, stat labels, funds | 耐久度, 燃料, 高/低/硬/軟/海/潜, 資金 (tile also has the typo "PIROT") | done |
| 1788_D6B0, 1788_1AD30, 1788_1BE90, 1788_1CFF0 | UI/GALUITEX | gallery label and buttons | CG達成率, CG鑑賞, シーン鑑賞, 音楽鑑賞 | done |
| 1793_20850 | UI/SLGUITEX | terrain/facility cards | 首都, 大都市 ... 発電所, 油田, ダム, 退避壕, 橋, 支出 | done |
| 1793_50D70, 1793_712A0, 1793_857D0 | UI/SLGUITEX | battle forecast, table header | 火力, 回数, 命中率, 兵器タイプ, 機数, 搭乗員 | done |
| 1793_DE730, 1793_17B250 | UI/SLGUITEX | repair/supply panels and buttons | 部隊名, 兵器名, 費用, 残資金, 修理, 補充, 燃料, 弾薬 | done |
| 1793_120DD0, 1793_1392F0 | UI/SLGUITEX | weapon header, situation table | 武器名称, 弾数, 現在武器, 作戦時間, 作戦予算, 部隊生存数 ... (also "DEFALT") | done |
| 1793_15AD30 | UI/SLGUITEX | buttons, status banners | 停止, 再開, 解除, ターン委任中, コンピューター陣営思考中 | done |
| 1793_1E1080 | UI/SLGUITEX | unit command labels | 待機, 移動, 攻撃1-4, 架橋, 武装交換, 妨害, 空挺, 補給, 変形, トーチカ, 占領 ... | done |
| 1793_1F0C20 .. 1793_200320 (6 keys) | UI/SLGUITEX | system menu buttons, 3 states | フェイズ終了, ターン終了, ターン委任, 出撃部隊一覧, 状況確認, プレイヤー変更 | done |
| 1794_22550, 1794_43360 | UI/SMUITEX | headers, faction setup | 勝敗条件, 陣営名, 担当, 生産タイプ, 資金, 比率 ... | done |
| 1795_21E90 | UI/SYSTEMMENU | table header | 兵器タイプ, 兵器名称, 機数, 価格 | done |
| 1747_0 | IMAGE/SLG | medal rank names | 勲七等 .. 勲一等 | done |
| 1371_0, 1736_0 | IMAGE | player change, rewards | プレイヤー変更, 陣営名, 参加者, 報酬, 軍資金 | done |
| 1789_B9B00, 1790_B9B00 | CHARA interiors | ship/train room labels | 作戦司令室, オフィス, 居住ブロック, 格納庫, 先頭車両 .. 最後車両 | done |
| 2668_105C0 | RF | battle animation HUD | 部隊名, 耐久度, 武器名称 | done |
| 1034_0 .. 1043_0 | IMAGE/ED | staff credits (D3: English) | 10 cards; names need zoomed reading before romanising | done |
| 1257_0 .. 1298_0 | IMAGE/EVENT | tutorial slides: game screenshots with captions, tables, faction chart (1259_0) | see sheets EVENT_15-18; several hold paragraphs | done |
| 1088_0 .. 1307_0, 944_0, 1026_0, 1027_0 | EVENT, BG | dummy placeholders | ダミー | keep (not shown, guess) |
| 1770_8C80, `PSP_GAME/ICON0.PNG`, OP movie | IMAGE, XMB, movie | game logo | 出撃!!乙女たちの戦場2 + subtitle | keep (D5: no official English logo) |
| `USRDIR/MOVIE/OTOSEN.PMF` | movie | name cards already carry romaji; song credits overlay is Japanese | 作詞, 作曲, 編曲, 監修 | done (`tools/movie.py`) |

Slide TU02 ("How the Game Flows") keeps two thumbnails of the Japanese game: their letters are 4 px high and can't be read
in either language (zoomed in the emulator, phase 8).

Of the keys in `gfx/sources.tsv` only 1260_0 (an empty grey panel) and 1290_0 (a map picture) have no lettering and so no labels;
`tests/test_graphics.py` holds the list. `tools/gfx.py` fails the build when a decoded texture differs from the original
anywhere outside its rects.

No Japanese: PSP_ADV (all), CHARA portraits/SLG256/cut-ins, ARM96/ARMS192 (all 878, bare units), BG
(except dummies), CONFIGUI, MSGWIN, PREPARE, TUTOTEX, LOADING, TRANS, EFFECT, RF models, `PIC1.PNG`.

The title menu (ニューゲーム ...) is font text from the EBOOT, not art. The rest of the menus seen only in play still
need the phase-5 marker tour.
