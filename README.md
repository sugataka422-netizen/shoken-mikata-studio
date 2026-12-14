# shoken-mikata-studio（非公開）

YouTube「証券マンのミカタ」の動画を作って、予約つきでアップロードするための道具一式です。

- `AUTOPILOT.md`：自動で起動した Claude が読む手順書（ルール・作り方・アップロード・報告）
- `setup/setup.sh`：新しい作業環境で道具をそろえる（フォント、VOICEVOX など）
- `work/`：動画を作るプログラム（新人ずんだもん d3、一問一答 v9、解説 v10、模試 v11、ショート shorts）と立ち絵
- `yt/`：YouTube へのアップロード（`yt.py`）。`token.json` はログインの情報なので、このリポジトリは非公開のままにしてください
- `channel/`：投稿情報・台本・字幕・企画書などの文書（動画ファイルは入れていません）
- `fonts/`：動画で使うフォント（Noto Sans JP・M PLUS Rounded 1c・Zen Kaku Gothic New、SIL Open Font License）
