# Isaac Sim のブラウザ操作

## カメラデモ

ブラウザのボタンから Isaac Sim の USD マテリアルを変更し、RTX で描画した同じカメラの新しい PNG を返す。合成シーンと色の判定は [smoke_render.py](../scripts/smoke_render.py) と共有する。

1. RTX GPU を使えるマシンのリポジトリ直下で `just doctor` が通ることを確認する。Node.js と npm を PATH に入れる。Playwright に含まれる Chromium を使う場合は `just browser-install`、既存 Chromium/Chrome を使う場合は `CHROME_BIN` にブラウザ実体のパスを指定してから同じレシピを実行する。
2. 端末 A で `just camera-demo`。`Isaac Sim camera demo ready` を待つ。初回は Kit と RTX の初期化に時間がかかる。
3. 端末 B から同じホストでの試験を実行する。出力先はまだ存在しないディレクトリを指定する。

```bash
just browser-check camera .run-results/camera-check
```

端末 B でも既存ブラウザを使う場合は `CHROME_BIN` を設定する。操作を目視で繰り返す場合は Chromium で `http://127.0.0.1:8211/` を開き、立方体を撮影してから **Blue material** をクリックし、画像が更新された画面を撮る。**Red material** で赤に戻せる。別の端末から手動で見る場合は SSH のローカルポート転送を使い、ホスト名とポートを合わせる。

```bash
ssh -N -L 127.0.0.1:8211:127.0.0.1:8211 <SSHホスト>
```

| 確認内容 | 成功条件 |
| --- | --- |
| 入力と描画 | Playwright が実際のボタンをクリック。Isaac Sim 側で USD 属性を変更し、RGB の画素判定に 8 回連続で合格した後に PNG を返す。 |
| 色 | ブラウザに表示した 320×240 PNG の中央 20×20 で、対象色が優位な画素が各回 200/400 以上。 |
| 証拠 | 新規出力先に `red.png`、`blue.png`、`red-restored.png`。処理中のブラウザ操作はスクリーンショットを開いて確認できる。 |

試験後は端末 A の `Ctrl-C` でデモを閉じる。

## NVIDIA WebRTC

Kit のフル画面を低遅延の映像として扱う経路。カメラデモとは起動レシピと完了条件が異なる。

1. `just webrtc-encoder` を実行し、NVENC が H.264 のフレームを生成できることを確認する。Stream SDK は TCP 49100 と UDP 47998 を使うため、外部に公開していないホストまたはコンテナ内で試験する。Kit のシグナリングは全インターフェイスで待ち受ける。
2. 端末 A で `just webrtc-sim`、端末 B で `just webrtc-viewer`。NVIDIA のサンプルを Git 管理外に生成し、`127.0.0.1:8210` で配信する。初回ビルドには Node.js 20 以上、npm 10 以上、Python 3 と npm レジストリへのアクセスが必要。
3. Kit のログに `app ready` が出て、ビューアーが起動したら、端末 C で `just browser-check webrtc .run-results/webrtc-check` を実行する。Chromium は Sim と同じネットワーク名前空間で起動する。TCP のページ転送だけでは UDP の動画が届かない。
4. 受信の判定は動画幅が正でデコード済みフレームが複数あること。次に `webrtc.png` を目視し、3D が表示されていれば画面の操作前後を撮影する。試験後に A と B の各プロセスを終了する。

RTX 5090 / 580.178.04 の Vast.ai 環境では Chromium からセッションが確立した直後に、Kit が `Failed to create video stream 0`、ブラウザが `SERVER_DISCONNECTED` を記録した。初回の接続は Kit の起動完了前だったため、新規に起動し、約 11 秒で `app ready` が出てから同じ接続を行った。再試験の動画は幅 0、高さ 0、デコード 0 フレームで、60 秒後に終了コード 1。FFmpeg の独立試験は `OpenEncodeSessionEx failed: unsupported device (2)`、終了コード 187。三次元表示と入力操作はこの経路では未達。インスタンス側で NVENC が利用できない詳細原因は未確定。

公式のポートと前提条件は [Isaac Sim 6.0.1 Livestream Clients](https://docs.isaacsim.omniverse.nvidia.com/6.0.1/installation/manual_livestream_clients.html)。ビューアーの生成と接続値は [NVIDIA の固定版 Web Viewer Dockerfile](https://github.com/isaac-sim/IsaacSim/blob/9160c0e95d85da98cb3906402f5784b6ad2bc33f/tools/docker/web-viewer/Dockerfile) を参照。
