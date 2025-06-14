# Misskeyリアクションモニター

Raspberry Pi Pico 2WとCircuitPythonを使って、MisskeyにWebSocket接続をして、リアクションの通知を表示するスクリプトです。

![Misskeyリアクションモニター](image/reaction_monitor.webp)

## 必要なもの

* Raspberry Pi Pico 2W
* いずれかの表示デバイス
    * ST7789系のディスプレイ
        * 320x240ピクセルを前提に作っています。それ以外は適宜デザインを調整してね
    * PicoDVI

## 必要なライブラリ

* CircuitPythonのbundleから次のライブラリ
    * adafruit_connection_manager
    * adafruit_display_shapes
    * adafruit_display_text
    * adafruit_imageload
    * adafruit_framebuf (PicoDVIを使う場合)
    * adafruit_requests
    * adafruit_st7789 (ST7789を使う場合)
    * adafruit_ticks
* WebSocketライブラリ
    * https://github.com/Neradoc/websockets-for-circuitpython
    * websockets ディレクトリを /lib に配置
* networks ライブラリ（このリポジトリにあるディレクトリを / に配置）
* displays ライブラリ（このリポジトリにあるディレクトリを / に配置）

## 設定

misskey_config.pyに、サーバードメイン名と、APIのトークンを指定します。converter_urlは、後述の画像コンバーターAPIのURLを指定します。
TODO: トークンの権限について

```
domain = "misskey.io"
token = ""
converter_url = "http://192.168.29.39:3039/convert"
```

akkie_wifi_config.pyに、接続する無線LANのSSIDとパスフレーズを設定します。複数指定可能です。

```
ap_list = (
  ('SSID', 'PASSPHRASE'),
)
```

## 画像コンバーターAPI

スクリプトの動作には、画像コンバーターAPIが必要です。resize-and-convert-to-bmp-api以下にあるスクリプトを実行して、 misskey_config.pyのconverter_url変数にURLを指定してください。

## ライセンス

MIT License