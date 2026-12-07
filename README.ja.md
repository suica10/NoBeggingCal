# NoBeggingCal

ディスプレイの校正だけを、静かにやるための DisplayCAL フォークです。

[DisplayCAL](https://displaycal.net/)（[displaycal-py3](https://github.com/eoyilmaz/displaycal-py3) 系統）をフォークし、[ArgyllCMS](https://www.argyllcms.com/) をエンジンに使います。測色器や分光測色器でモニターを校正し、ICC プロファイルを作る。本来の仕事は上流と同じです。

**状態：リリース準備中。** 最初の公開ビルドを用意しています。

## なぜフォークしたか

DisplayCAL は良いソフトです。ただ起動のたびに寄付ダイアログが出ます。フリーで配るなら配る、出さないなら出さない。起動のたびに帽子を回してくるのは違うと思いました。

このフォークで変えたのは、その部分です。

- **寄付ダイアログを出しません。** 起動時にも、それ以外でも。アップデートで設定が戻っても復活しないよう、コード側で止めています。
- **プロファイル適用まわりの修正（作業中）。** Windows 環境によっては、DisplayCAL 自身が作ったプロファイルを GUI から読み込めず、適用もできないことがあります。その経路をソースで追い、公開の場で直しています。
- **日本語化（作業中）。** 上流の国際化の仕組みに沿って、日本語カタログを用意しています。

名前が仕様です。このソフトが計算するのは色だけです。**CAL は calibration の CAL であって、人の財布を計算する CAL ではありません。**

## できること

DisplayCAL でできることは、そのままできます。

- ArgyllCMS によるディスプレイの校正とプロファイル作成
- ICC プロファイル生成（LUT／マトリクス、白色点の単点・多点）
- プロファイルの検証とレポート
- 写真・映像向けの 3D LUT 作成
- Spyder、ColorMunki、i1 など、ArgyllCMS が対応する測色器

## 動作環境

- Windows、macOS、Linux
- ArgyllCMS が対応する測色器
- ArgyllCMS 本体（配布パッケージには同梱）

## クレジット

- **DisplayCAL** — Florian Höch 氏が作り、displaycal-py3 のメンテナーが引き継いだソフトです。このフォークはその仕事の上にあります。
- **ArgyllCMS** — Graeme Gill 氏によるカラーマネジメントエンジン。測定とプロファイル生成の実働はこちらです。

## ライセンス

DisplayCAL と同じく GPL-3.0 です。`LICENSE` を見てください。

---

English: [README.md](README.md)
