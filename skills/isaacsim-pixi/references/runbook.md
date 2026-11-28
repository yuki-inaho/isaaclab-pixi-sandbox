# 実行手順と前提

## 導入と実行環境

- 依存関係と対象プラットフォームは [pixi.toml](../../../pixi.toml) と [pixi.lock](../../../pixi.lock) に従う。現在は Isaac Sim 6.0.1、Python 3.12、torch CUDA 12.8、Linux x86_64 / glibc 2.35 以上。NVIDIA GPU とドライバー、Vulkan ローダーと NVIDIA ICD、導入時のパッケージ配布先へのアクセス、および空き容量が必要。
- `just pixi-version` は実際に選択したパスと版を出す。`PIXI_BIN` が指定されていればその実行ファイル、次に実行可能な `./.tools/pixi`、最後に PATH の `pixi` を使う。導入済みの版と揃える。パスに空白があっても単一の実行ファイルとして渡す。相対パスは justfile のある場所を基準にする。
- `just install` は `scripts/bootstrap.sh` で必要な Isaac Lab ソースを用意してから `pixi install --locked` を実行する。既存の Lab checkout は変更しない。新規環境では Git とネットワークが必要。その他の Pixi レシピは `--locked --no-install` で既存環境を使う。checkout を移動・改名した場合は新しい場所で prefix を再作成し、診断から再実行する。
- コンソールログを残す場合は Bash で `set -o pipefail` を設定し、書き込める成果物ディレクトリで `just image "$out/cube.png" 2>&1 | tee "$out/render.log"` のように実行する。直後の `PIPESTATUS[0]` が Just の終了状態。明示した時間上限に達した場合はログの `timeout` や exit 124 を保管する。
- カメラ試験は [smoke_render.py](../../../scripts/smoke_render.py) の合成シーンを使う。書き込める既存ディレクトリと新規 PNG 名を渡す。RTX の初回シェーダーコンパイル待ちを含む全体の上限は600秒。物理の落下試験は別に [smoke_test.py](../../../scripts/smoke_test.py) で実行する。`just verify-image` は保存済み画像を再読込して判定する。

## KasmVNC

1. 既存デスクトップの許可された X11 セッションで `DISPLAY` と必要な `XAUTHORITY` を確認する。`xdpyinfo` が通ることを確認して `just gui` を起動する。
2. 認証ファイルが別ユーザーの所有で読めない場合は、管理権限のある作業者が対象ユーザーだけ読める一時コピーを渡す。共有 X11 のアクセス制御や認証ファイルの権限を広げない。試験後はコピーを削除する。
3. `just gui-windows` で `wmctrl -lG` の一覧を読み、Isaac Sim のウィンドウ ID を得る。Stage の `/World` をクリックして Property の変化を確認する。ビューポートが描画されたら、Cube を作成して選択またはカメラを動かし、その変化を確認する。
4. `just gui-capture <window-id> <output.png>` は `xwd` と `ffmpeg` で対象ウィンドウを保存する。新規ファイル名を使い、PNG を開いて 3D 物体と操作結果を確認する。
5. Vulkan を切り分ける場合は、許可された同じセッションで NVIDIA ICD の設定を確認して `vkcube --c 120` を実行する。描画が黒い場合は Kit のログの最初のフレーム待ちと `app ready` の有無を確認する。ROS 連携が不要な比較試行では `just gui --/isaac/startup/ros_bridge_extension=` を使用できる。

### 保存済み設定を外した再試行

通常起動で黒い場合は、同じ X11 セッションで `just gui-isolated` を使う。保存済み設定の読込と書込を無効にし、一時設定のパスを `.run-results/kasm/` に置く。最初の試行では Kit の `app ready` まで約113秒かかった。初回は少なくともそれを含む時間を取って、ビューポートにグリッドと FPS が表示されるか確認する。

1. `just gui-windows` でタイトルが `Isaac Sim Full` のウィンドウを特定し、`just gui-capture` で空の Stage を撮影する。
2. **Create → Mesh → Cube** で合成立方体を作る。`/World/Cube` が Stage と Property に表示され、3D ビューポートに立方体と移動ハンドルがあることを確認・撮影する。
3. ビューポートの Z ハンドルをドラッグし、画面上の位置と Property の `Translate Z` が変わった状態を撮影する。既存の Stage に書き込まず、作業後に検証用ウィンドウを閉じる。

設定の意味は [Omniverse Kit の設定リファレンス](https://docs.omniverse.nvidia.com/kit/docs/kit-manual/latest/guide/configuring.html)。

## 固定資料と実行制約

- [isaac-pixi の固定コミット](https://github.com/Chandan-kumar-R/isaac-pixi/tree/f9c416238488bc61786efd7fc4ff71aad98d03e4) が、このプロジェクトの Pixi 設定と起動方法の出発点。
- [参考構成の pixi 設定](https://github.com/AtharvaBhorpe/isaaclab-pixi/blob/53d0dd7af9a51a4d362539350fde8befffe69dfe/pixi.toml) は Sim 5.1 系。現在の 6.0.1 と混ぜず、固定設定の比較資料として扱う。
- [RGB・深度の取得例](https://github.com/learnsyslab/g1-mocap-free-box-locomanipulation/blob/9c0213de26f92fa924fbf69497fc701f750b394c/training/scripts/eval/render_student_rollout.py) と [未実行と記された PNG 保存例](https://github.com/goldenpuffle123/pixi_isaacsim/blob/8e92920fe397f343e4cc5bb34cf2547707d7534e/tools/isaac_spawn_camera.py) は実装の参照。
- [NVIDIA の WebRTC 用 Docker 構成](https://github.com/isaac-sim/IsaacSim/tree/9160c0e95d85da98cb3906402f5784b6ad2bc33f/tools/docker) は配信元の GPU・描画・符号化・接続が前提。初期の別環境では拡張の解決で止まった。現在の手順と判定は [ブラウザ操作](../../../docs/BROWSER.md) を参照。
- 比較手順の参照は [Harness² の ordinary task 指針](https://github.com/yuki-inaho/harness2/blob/958fcbdc83d7893bee3c65a839b7699d80b9f283/docs/ORDINARY_TASKS.md) と [yuki-inaho/skills の Harness² スキル](https://github.com/yuki-inaho/skills/blob/d773bd147b6ac9130c7cca95ca3afa8ff473d623/skills/harness2-portable-workflow/SKILL.md)。確認したローカル checkout はそれぞれ `958fcbd` と `d773bd1`。
