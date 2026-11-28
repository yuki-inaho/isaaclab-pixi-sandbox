# isaaclab-pixi-sandbox オンボーディングガイド

| 項目 | 内容 |
| --- | --- |
| 確認日 | 2026-11-28 JST |
| 対象 | `isaaclab-pixi-sandbox` の Linux x86_64 GPU 環境を引き継ぐ作業者・エージェント |
| 基準の版 | 上流 [isaac-pixi の `f9c4162`](https://github.com/Chandan-kumar-R/isaac-pixi/tree/f9c416238488bc61786efd7fc4ff71aad98d03e4) と本ガイドを含む `main`。依存の正本は [pixi.lock](../pixi.lock)。 |
| 目的 | 過去の会話を開かず、Sim のセットアップ、物理・カメラ確認、ブラウザ操作を再現し、描画経路ごとの状態を判定する。 |

## 目次

1. [プロジェクト概要](#プロジェクト概要)
2. [現状を確認する順序](#現状を確認する順序)
3. [現在の状態と成果物](#現在の状態と成果物)
4. [前提条件と環境セットアップ](#前提条件と環境セットアップ)
5. [動作と成果物の確認](#動作と成果物の確認)
6. [トラブルシューティング](#トラブルシューティング)
7. [次の作業](#次の作業)
8. [引き継ぎチェックリスト](#引き継ぎチェックリスト)
9. [更新履歴](#更新履歴)

## プロジェクト概要

Isaac Sim 6.0.1 の固定環境を Vast.ai の RTX 5090 上で起動し、次の GPU 環境にも持ち込める形にした。合成 USD シーンをその場で生成するので、診断・物理・カメラの入力を別途取得する必要はない。ブラウザ用のデモでは、クリックから USD マテリアル変更、カメラの再描画、画面上の画素判定までを辿れる。Isaac Lab は選択式の別環境として定義している。

| 構成要素 | 役割 | 読み始める場所 |
| --- | --- | --- |
| Pixi | Sim と Lab の独立した環境、CUDA と Python の版固定 | [pixi.toml](../pixi.toml)、[README](../README.md) の Requirements と Isaac Lab |
| Just | 導入、診断、テスト、ブラウザ試験の入口 | [justfile](../justfile) |
| GPU テスト | 立方体落下の物理検証と RGB レンダリング | [smoke_test.py](../scripts/smoke_test.py)、[smoke_render.py](../scripts/smoke_render.py) |
| ブラウザ | Isaac Sim カメラデモと NVIDIA WebRTC の検証 | [ブラウザ操作](BROWSER.md) |
| スキル | 実行、観測、比較試験の手順 | [SKILL.md](../skills/isaacsim-pixi/SKILL.md)、[実行手順](../skills/isaacsim-pixi/references/runbook.md) |

## 現状を確認する順序

1. リポジトリ直下で `git rev-parse --show-toplevel`、`git status --short --branch`、`git log -1 --format='%h %s'` を実行する。チェックアウトと適用される作業指示を確認する。
2. [README](../README.md) の Sandbox quick start と [検証記録](../skills/isaacsim-pixi/references/observations.md) を読む。対象の機能がどの表示経路で確認されたかを見る。
3. [下の状態表](#現在の状態と成果物) と手元の `.run-results/` を照合する。出力がある場合は実行時の版とコマンドを確認する。カメラ PNG は `just verify-image` で再判定できる。
4. 再実行する項目だけ [justfile](../justfile) と [環境セットアップ](#前提条件と環境セットアップ) を確認する。ドキュメントの引き継ぎだけなら、ここまでで着手できる。

## 現在の状態と成果物

| 対象 | 状態と確認範囲 | 根拠・期待する成果物 |
| --- | --- | --- |
| Sim 導入と診断 | RTX 5090、Ubuntu 24.04、ドライバー 580.178.04 で確認済み | `just doctor` が 0。CUDA が RTX 5090 を認識し、NVIDIA Vulkan ICD を使用。 |
| Headless 物理 | 合成シーンの立方体が床に落下して静止 | スモークの標準出力に開始高さ、二時点の高さ、判定。 |
| Headless カメラ | 合成シーンの RGB 保存と再判定を確認済み | `just image` に指定した 320×240 PNG。中心の赤画素を `just verify-image` で再判定。 |
| Playwright カメラデモ | ブラウザからマテリアルを赤→青→赤と変更し、GPU カメラ画像の変化を確認 | `just browser-check camera` の出力先に PNG 3 枚。中心 20×20 の色を判定。 |
| KasmVNC | 初期試行では黒。設定を分離した試行で 3D 物体の作成と移動を確認済み | [KasmVNC の再試行](../skills/isaacsim-pixi/references/runbook.md#保存済み設定を外した再試行)。`Translate Z` が 0.5 から 1.32954 に変化。 |
| NVIDIA WebRTC | ブラウザのセッション確立まで確認済み。動画 0 フレームで切断 | [ブラウザ操作の結果](BROWSER.md#nvidia-webrtc)。同じインスタンスで NVENC が `unsupported device`。 |
| Isaac Lab | v3.0.0-beta2 のソースを用意。Lab 環境の起動・学習は未検証 | [pixi.toml](../pixi.toml) の `lab` と [README](../README.md) の Isaac Lab。 |

検証用に生成した PNG とログは `.run-results/` の指定先に保存する。別の checkout では以下のコマンドで再生成できる。元の端末ログや調査アーカイブがなくても手順は実行できる。

## 前提条件と環境セットアップ

| 前提 | 条件 | 確認方法 |
| --- | --- | --- |
| OS と GPU | Linux x86_64、glibc 2.35 以上、CUDA 12.8 対応 NVIDIA ドライバー、NVIDIA Vulkan ICD | `getconf GNU_LIBC_VERSION`、`nvidia-smi`、`just doctor` |
| ツール | Git、Just、GNU timeout、Pixi。検証時は Pixi 0.85.0 / Just 1.58.0 | `just --version`、`just pixi-version` |
| 取得先・容量 | conda-forge、PyPI、NVIDIA、PyTorch、GitHub へのネットワークと、Pixi の環境・キャッシュ用の空き容量 | `df -h .`。実測では移動前に作成した default prefix は約 26 GB。 |
| オプション | ブラウザに Node 22/npm と Chrome または Playwright Chromium。Kasm に認証済み X11、`xdpyinfo`、`wmctrl`、`xwd`、FFmpeg | [ブラウザ操作](BROWSER.md)、[KasmVNC 手順](../skills/isaacsim-pixi/references/runbook.md#kasmvnc) |

作業ディレクトリは対象の Git ルート。未取得なら `git clone https://github.com/yuki-inaho/isaaclab-pixi-sandbox.git` で取得する。配布済みの Pixi は [v0.85.0 リリース](https://github.com/prefix-dev/pixi/releases/tag/v0.85.0) から Linux x86_64 バイナリを入手し、PATH または `.tools/pixi` に置く。必要に応じて `PIXI_BIN` で実行ファイルを指定する。

```bash
just pixi-version
just doctor
```

prefix が未導入の場合は `just install` の後に `just doctor` を行う。既存環境を移動して Pixi が再利用を拒んだ場合は、旧 prefix を退避してから新しい場所で `just install` を行う。Isaac Lab を導入する場合の入口は `just bootstrap` と `pixi install --locked -e lab`。後者は Lab が必要な作業で実行する。

## 動作と成果物の確認

リポジトリ直下で実行する。次の PNG 名を既に使用している場合は新しい名前を選ぶ。

```bash
mkdir -p .run-results
just smoke
just image .run-results/cube.png
just verify-image .run-results/cube.png
```

| 試験 | 成功条件 |
| --- | --- |
| 物理 | 300、330 ステップ時の立方体の高さが双方とも 0.100 m の ±0.020 m、差が 0.005 m 以内、終了コード 0。 |
| カメラ | 320×240 の PNG が保存され、中心 20×20 のうち半数以上で赤が優位、保存側と再読込側がともに 0。 |
| ブラウザ | [カメラデモの手順](BROWSER.md#カメラデモ)に沿い、応答と画面上の画素の両方が条件を満たす。 |

## トラブルシューティング

| 症状 | 切り分けと復帰後の確認 |
| --- | --- |
| Pixi が見つからない、SSH で Just が見つからない | `just pixi-version` と `command -v just`。導入場所を PATH に加えるか Pixi は `PIXI_BIN` を指定。 |
| 物理・画像が timeout または画像が空 | 初回のコンパイルやアセット待ちを Kit ログで確認する。新しい出力名で再実行し、終了コードと PNG の再判定を確認する。 |
| Kasm の 3D が黒い | 認証済みの同じ X11 で `just gui-isolated`。初回は Kit の `app ready` まで約113秒を要した。必要なら `vkcube --c 120` で Vulkan を確認する。 |
| WebRTC が接続直後に切断 | `just webrtc-encoder` と [ブラウザ試験](BROWSER.md#nvidia-webrtc) で符号化と受信フレームを確認する。 |

## 次の作業

1. Kasm の黒画面を調べる場合は、通常起動と `just gui-isolated` を同じ待ち時間で比較する。Kit の `await_viewport`、実フレーム、操作後の画像を記録する。
2. WebRTC が必要な場合は、`just webrtc-encoder` が 0 の環境で `just browser-check webrtc` を再試行する。動画の受信に続けて、視認したコントロールを操作し、操作前後の画面を保存する。
3. Lab を使う場合は別 prefix でタスク一覧を確認し、使うタスクの短い実行と出力を記録する。

## 引き継ぎチェックリスト

- [ ] リポジトリの場所、版、作業ツリーの変更を確認した。
- [ ] README、Just のレシピ、対象機能の検証記録を読んだ。
- [ ] 実行入口、入力、ログ・PNG の出力先を特定した。
- [ ] GPU と依存を確認し、足りないものを準備した。
- [ ] 依頼に必要な試験を実行し、終了コードと出力を確認した。
- [ ] 未確認の条件と次の試験の完了条件を記録した。

## 更新履歴

| 日付 | 更新内容 |
| --- | --- |
| 2026-11-28 | 初版。Pixi セットアップと GPU 検証、ブラウザ操作、Kasm・WebRTC の状態を記録。 |
