<img src="assets/icon.svg" width="64" height="64" alt="">

# StackChan-Lab

製品版スタックチャン（M5Stack K151-R）を、**本体を改造せず 3D プリントだけ**で遊び道具にするプロジェクト集です。

| フォルダ | 内容 | 状態 |
|---|---|---|
| [projects/01-fishing-game](projects/01-fishing-game/README.md) | 釣り・クレーンゲーム | 印刷データあり。実物での確認はこれから |
| [projects/04-nod-steering-car](projects/04-nod-steering-car/README.md) | うなずきハンドルのラジコンカー | 構想 |
| [projects/06-marble-factory](projects/06-marble-factory/README.md) | 無限ビー玉工場 | 構想 |
| [ideas](ideas/README.md) | 案の一覧と 3D の動作イメージ | 記録 |
| [shared](shared/README.md) | **本体の仕様・寸法・形状コード（共通資料）** | どのプロジェクトからも参照 |

## 決まりごと

- 作るものごとに `projects/番号-名前/` を作り、設計・印刷データ・説明書をその中にまとめます（番号は案の番号）。
- 本体の寸法や仕様は各プロジェクトに書き写さず、`shared/` を参照します。新しく分かったことも `shared/` に足します。
- プリンタは Bambu Lab P1S（0.4 mm ノズル）。印刷データは Bambu Studio でそのまま開ける 3MF にします。

## 準備（設計を変えるとき）

```
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
```
