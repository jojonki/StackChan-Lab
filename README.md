<img src="assets/icon.svg" width="64" height="64" alt="">

# StackChan-Lab

製品版スタックチャン（M5Stack K151-R）を、**本体を改造せず 3D プリントだけ**で遊び道具にするプロジェクト集です。

## プロジェクト

| フォルダ | 内容 | 状態 | 始めた日 |
|---|---|---|---|
| [nod-steering-car](projects/nod-steering-car/README.md) | うなずきハンドルのラジコンカー | **走行を実機で確認**（2027-01-01） | 2026-12-28 |
| [fishing-game](projects/fishing-game/README.md) | 釣り・クレーンゲーム | 終了。リーチが固定でつまらなかった | 2026-12-28 |
| [marble-factory](projects/marble-factory/README.md) | 無限ビー玉工場 | 構想 | まだ |

ラジコンカーの足元を回す部分は、Yeq6X さんの [stackchan-strider](https://github.com/Yeq6X/stackchan-strider)（MIT）が元です（[詳しく](projects/nod-steering-car/README.md#元にした設計とライセンス)）。

## 共通のもの

- [shared](shared/README.md): **本体の仕様・寸法・形状コード。** どのプロジェクトからも参照します。
- [ideas](ideas/README.md): 案の一覧と、3D の動作イメージ。

## 決まりごと

- 作るものごとに `projects/英語の名前/` を作り、設計・印刷データ・説明書をその中にまとめます。番号は付けず、状態と始めた日は上の表に書きます。
- 本体の寸法や仕様は各プロジェクトに書き写さず、`shared/` を参照します。新しく分かったことも `shared/` に足します。
- ほかの人の設計やコードを使ったら、**どこを借り、どこを新しく作ったか**を、そのプロジェクトの README に書きます。元のライセンス文も一緒に置きます。
- プリンタは Bambu Lab P1S（0.4 mm ノズル）。印刷データは Bambu Studio でそのまま開ける 3MF にします。

## 準備（設計を変えるとき）

```
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
```
