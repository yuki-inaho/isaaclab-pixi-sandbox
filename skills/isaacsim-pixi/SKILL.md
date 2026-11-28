---
name: isaacsim-pixi
description: "Use for Isaac Sim Pixi setup, headless physics and camera checks, or visual operation through KasmVNC, WebRTC or Playwright."
---

# Isaac Sim の pixi 導入と動作確認

## When to use

このリポジトリの Isaac Sim を導入し、依頼された操作と成果物を実機で確認する。まずリポジトリ直下の [justfile](../../justfile) を使う。環境条件、GUI の操作手順、固定参照は [実行手順](references/runbook.md)、この環境の実測は [検証記録](references/observations.md) を参照する。

## Prerequisites

Linux 上の NVIDIA GPU とドライバー、Vulkan ローダーと NVIDIA ICD、Pixi と Just を用意する。GUI 試験には認証済み X11 セッションと `xdpyinfo`、ウィンドウ確認・撮影には `wmctrl`、`xwd`、`ffmpeg` が要る。

## Procedure

```bash
just pixi-version
just install
just doctor
just smoke
mkdir -p .run-results
just image .run-results/cube.png
just verify-image .run-results/cube.png
```

必要な項目だけ実行する。導入済みの環境では既存 prefix を使う。別の作業者が導入中なら重複して実行しない。GUI は許可された Kasm セッション内で `just gui` を使い、Stage の選択結果、3D 物体の表示、ビューポートの入力反応を確認する。`just gui-windows` と `just gui-capture` で対象ウィンドウの画像を保存し、実際に開く。検証用に起動したプロセスは作業終了時に閉じる。

ブラウザでは [操作手順](../../docs/BROWSER.md) に沿って表示を撮影し、画像で確認したコントロールを操作する。操作後に画素または表示内容の変化を確認する。`just browser-check camera` で合成 USD の色変更を再現できる。WebRTC を対象とする場合は、`just webrtc-encoder` と `just browser-check webrtc` で動画のデコードまでを判定する。

## Verification

- 導入・診断では終了状態と版、GPU、ドライバー、CUDA、Vulkan ICD を記録する。
- 物理では開始時および終盤の二時点で立方体の高さと終了コードを確認する。
- カメラではこの試験の PNG が 320×240 RGB で、非黒画素と中心の赤い立方体があることを確認する。
- GUI ではウィンドウ表示、パネル操作、3D 描画と操作を個別に判定する。黒画面や FPS 0、描画待ちのログは未達の証拠として保存する。

## Failure handling

通常は上記の実行と検証だけで進める。変更を比較する必要が生じたら、Harness² の考え方を小さく適用する。

1. **Baseline** — 版、lock のハッシュ、GPU、起動引数、表示経路、入力、判定条件、時間上限を記録し、最初の出力を保存する。
2. **Propose** — 観測した停止箇所に対応する可逆的な変更を提案する。例えば ROS Bridge の影響を調べる場合は、それだけを起動オプションで変える。
3. **Probe** — 同じ判定条件で再実行し、終了コード、ログ、画像を別名で保存する。複数の条件を変えた場合は変更点を併記し、単独の効果は未確認とする。
4. **Compose** — 依頼された結果まで確認できた変更を手順に取り込む。結果が変わらない場合は既存手順を維持し、切り分け結果だけを残す。

成功、失敗、タイムアウト、中断、未実行を区別する。この手順で行う比較は現場での切り分けであり、native Harness² の実行や一般化を主張するには別の証拠が要る。

## Growth log

環境固有の観測と成果物は [検証記録](references/observations.md) に残す。
