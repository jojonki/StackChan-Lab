# スタックチャン共通資料（K151 / K151-R）

どのプロジェクトからも使う、本体の寸法・動き・通信の仕様です。形状コードは [stackchan.py](stackchan.py)、公式 STL は [stackchan_ref/](stackchan_ref/) にあります。

Bambu Studio の 3MF を作ってスライスまで確かめる共通コードは [bambu.py](bambu.py) です。

```python
sys.path.insert(0, "<リポジトリのルート>")
from shared import stackchan as sc
sc.base(); sc.neck(); sc.shell(); sc.core()   # 本体の形（Manifold）
sc.pose(部品, pitch=45, yaw=30)                # 頭に付けた部品を動かす
```

座標は、ヨー軸 = Z、置き面 z=0、正面 = +Y、単位 mm。**−X がスタックチャン自身の左**（向かい合って見ると右）です。

## 寸法と重さ

| 項目 | 値 | 出所 |
|---|---|---|
| 全体 | 幅 54 × 奥行 61.5 × 高さ 70.5 mm | 公式外形図 |
| 重さ | 本体 187.2 g、リモコン 37.6 g | 公式 |
| 頭 | 幅 54、z = 16.5〜70.5 | 公式外形図 |
| 土台 | x ±24、y −24〜+32、高さ 8 mm（中央の円は 11.1 mm まで） | 公式 STL |
| ヨー軸から画面まで | 33.5 mm | **推定** |
| うなずき軸の高さ | 43 mm | **推定** |

## 取り付けに使える場所

- **頭の両側面の LEGO テクニック互換穴**: 左右 3 つずつ。直径 4.85 mm、入口のざぐり 6.1 mm × 深さ 約 1 mm、壁の厚み 7 mm（|x| = 20〜27）で貫通。中心は z = 60.5、y = −10.3 / −2.3 / +5.7（8 mm 間隔）。
  - **実物での結果（2026-12-28）: 印刷した抜け止め付きのピンは、硬すぎて本体を傷つけそうだった。** 軸 4.70 mm・先端のふくらみ 5.45 mm・割り幅 1.1 mm のピンを 3 本同時に差す形（[釣りゲーム](../projects/fishing-game/README.md)のさお）。
  - 次からの決まり: 抜け止めのふくらみは付けない。本体側に差すのは市販の LEGO テクニックのピンか、ふくらみのない細めのピンにする。先にピン 1 本だけの試し片で、指の力で抜き差しできることを確かめる。硬いときは、本体ではなく印刷物の側が負ける形にする。
- **穴を使わない付け方**: 頭を左右から板で挟む（すきま 片側 0.2 mm、[stackchan-strider](https://github.com/Yeq6X/stackchan-strider) が実機で使用）。土台は形に合わせた枠に置く（すきま 0.25 mm）。
- 頭の背中は開いていて、板を当てられるのは左右のふち（|x| = 25〜27、y ≈ −27.2、z ≈ 29〜69。公式 STL から）だけ。上端は 2 mm 後ろへ出ている。
- 土台の底: LEGO 互換穴が 4 つ（32 × 48 mm 間隔）。

## ふさいではいけない場所

- 正面: 画面、画面下のカメラと近接センサー
- 頭の上面: なでるセンサー、Grove 端子 2 つ
- 右側面（+X）: 電源ボタン、USB-C、Grove 端子
- 左側面（−X）: 前寄りにスピーカーの穴
- 側面上部: LED の光る帯（z = 67〜69）
- 土台の後ろ: USB-C（充電）

## 動き

| | 左右（ヨー） | 上下（ピッチ） |
|---|---|---|
| サーボ | SCS0009、ID 1 | SCS0009、ID 2 |
| 範囲 | 360° 連続回転も可 | 純正ファームは 3〜87° に制限 |
| 過負荷の保護（純正ファーム） | なし | あり |

- 上下は 0° が水平で、上向きにだけ動きます。公式の推奨は 5〜85°。
- トルクは 1 軸の定格が約 64 mN·m（stackchan-strider の資料の値）。頭に付けるものは **30 mN·m 以下**を目安にします（例: 12 cm 先に 25 g）。

## 付属リモコン（StickC-Plus + Hat Mini JoyC）

- 通信は ESP-NOW。本体は `ESPNOW.REMOTE` アプリで Receiver にし、チャンネルと ID を合わせます。リモコン側の ID 0 は全員宛てです。
- **スティックの角度が、そのまま首の角度になります**（速度ではありません）。左右いっぱいで ±128°、上下いっぱいで 0〜90°。手を離すと左右 0°・上向き 45° に戻ります。
- 公式部品 [esp-now](https://github.com/espressif/esp-now) の形式で送るので、ESP-NOW で直接受けるときは先頭 20 バイトが見出し（2 バイト目が中身の長さ）、そのあとに下の 8 バイトが来ます（2027-01-01、ラジコンカーのファームで受信を実機で確認）。
- パケット（8 バイト）: `[宛先ID u8][ヨー i16][ピッチ i16][速度 i16][ボタン u8]`。角度は 0.1° 単位、リトルエンディアン。リモコンが送る速度は 600 固定です。スティックが 0.5° 以上動いたときだけ送ります。

## 電気まわり

- 制御は CoreS3（ESP32-S3）、バッテリー 550 mAh。
- Grove: PORT.A = G2/G1、PORT.B = G9/G8、PORT.C = G17/G18（各 5V・GND つき。流せる電流は公式に記載なし）。
- サーボのバス: UART1、1 Mbps、TX = G6、RX = G7。サーボ電源は PY32 IO エキスパンダのピン 0（StackChanMove のソースより）。
- 専用ファームを書く前に、フラッシュ 16 MB 全体をバックアップします。

## 出所

- [公式ドキュメント](https://docs.m5stack.com/en/StackChan)、[公式外形図](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1205/Model_Size.png)
- [m5stack/StackChan](https://github.com/m5stack/StackChan)（本体とリモコンの純正ファーム）
- [m5stack/M5_Hardware](https://github.com/m5stack/M5_Hardware)（公式 STL、MIT。ライセンス文は `stackchan_ref/LICENSE`）
- [Yeq6X/stackchan-strider](https://github.com/Yeq6X/stackchan-strider)（MIT。組み合わせ位置とトルクの値）
- [StackChanMove](https://github.com/sonodatetsuri-fsr/StackChanMove)（MIT。サーボの配線）
