# Vast.ai 実測記録

2026-11-28 JST。Isaac Sim 6.0.1.0、Ubuntu 24.04.5、glibc 2.39、NVIDIA GeForce RTX 5090、ドライバー 580.178.04。リポジトリの基準コミットは `f9c4162`。試験追加時の `pixi.lock` の SHA-256 は `0a60025942c5bc1ed38e6cdace2f5853995c306d667ebfb7411ffa6efb2fa0bf`。

| 確認項目 | 実測 |
| --- | --- |
| Pixi 選択 | Just 1.58.0。既定の `./.tools/pixi` は 0.85.0。プロジェクト内バイナリのない一時ディレクトリでは PATH の 0.77.1。`PIXI_BIN=pixi` でも 0.77.1。 |
| 導入と診断 | `just install` を導入済み prefix で再実行し、終了コード 0。`just doctor` も 0。CUDA が RTX 5090 を認識し、Vulkan ローダーと NVIDIA ICD を検出。環境内 libstdc++ の CXXABI チェックは警告。 |
| Headless 物理 | 300 ステップで立方体の高さが 2.000 m から 0.100 m。終了コード 0。 |
| Headless カメラ | `just image` と `just verify-image` はともに 0。320×240 の RGB PNG を再読込し、非黒 76,800 / 76,800 画素、赤の判定に該当 30,209 画素。目視でも赤い立方体を確認。 |
| KasmVNC と Vulkan | 同じ X11 セッションで NVIDIA ICD の `vkcube --c 120` が RTX 5090 を選択して終了コード 0。`just gui-windows` と `just gui-capture` は短時間の vkcube ウィンドウで確認し、500×500 の PNG を保存。 |
| KasmVNC と Isaac Sim | ウィンドウを表示。`/World` を選択すると Property パネルが更新。ビューポートは黒、FPS 0。通常起動は約109秒後も最初のフレーム待ち。ROS Bridge 無効化、Hydra マルチティック無効化、メインループ設定変更でも再現。3D 表示・操作の根本原因は未確定。 |

画像の初回は Replicator がアセット待ちの上限に達し、全体も exit 124 でタイムアウトした。次の試行は RTX シェーダーのコンパイル待ちの後に PNG を残さず終了した。Kit の高速終了では終了コード 0 が残ったため、画像がないこの試行は失敗と判定した。最終試験は明示的な赤色マテリアル、タイムライン再生、RGB ポーリング、単一ティック RTX を組み合わせ、保存画像の判定結果を Kit の終了コードに渡した。複数条件を変更しており、変更ごとの効果は未測定。

最終版は、存在しない親ディレクトリへの保存を意図的に試した場合にも、`FileNotFoundError` を記録して終了コード 1 を返した。

この記録は過去のテスト出力を要約したもの。新しい実行ログ、PNG、ブラウザ操作の記録は `.run-results/` に保存する。再生成には [実行手順](runbook.md) を使う。Isaac Lab タスクと native Harness² は実行していない。


## ディレクトリ改名後の確認

isaaclab-pixi-sandbox に改名後、Pixi は環境の移動を検出して再利用を拒否した。旧環境を .pixi/envs/default-before-move に保持し、pixi install --locked で新規 prefix を作成して終了コード 0。旧環境は約 26 GB を使用する。

非対話 SSH では最初 just が PATH になく終了コード 127。~/.local/bin を PATH に追加し、再試行した just smoke は 150 秒の上限でタイムアウトした。上限を 600 秒に変更した再試行は終了コード 0。300 ステップ後の高さは 0.100 m。just image と just verify-image はともに終了コード 0。画像は 320×240、非黒 76,800 画素、赤 30,208 画素。.run-results/ にログと終了コードを保存した。

## 公開前の再検証

- **KasmVNC**。保存済み設定の読込・書込を無効化すると、試行1は 112.572 秒、試行2は 15.584 秒で `app ready`。両試行でグリッドと FPS を確認した。試行2では `Create → Mesh → Cube` で `/World/Cube` が表示され、3D ビューポートの Z ハンドルをドラッグすると `Translate Z` が 0.5 から 1.32954 に変化した。初期の通常起動との条件差には待ち時間もあり、黒画面の根本原因は未確定。
- **ブラウザカメラ**。Playwright 1.56.1 がボタンを押し、赤→青→赤の PNG を保存。表示された 320×240 フレームの中央 20×20 で一致した画素数は 400、393、400。スクリーンショットを目視し、切り替え直後の残色を減らすために RGB を取得するたびに色を判定し、8 回連続で一致してから表示するようにした。
- **WebRTC**。ブラウザ側のシグナリングとセッション開始を確認したが、Kit の `Failed to create video stream 0` で切断。Kit の `app ready`（再試験では起動後 11.037 秒）を待ってから接続しても再現した。H.264 の独立検査も `OpenEncodeSessionEx failed: unsupported device (2)` で終了コード 187。再現手順と判定は [ブラウザ操作](../../../docs/BROWSER.md#nvidia-webrtc)。
- **物理**。検査を強化した版で、300 および 330 ステップ時点とも 0.100 m。開始時は 2.000 m。終了コード 0。
- **画像**。320×240 PNG を保存して再読込できた。非黒 76,800 画素、赤判定 30,207 画素。
