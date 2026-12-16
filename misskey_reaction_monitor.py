# Misskey Reaction monitor
# 2025 Akkiesoft
# MIT License

import time
import board
from digitalio import DigitalInOut, Direction
import supervisor
import gc

from displayio import Group, TileGrid, Palette
from adafruit_display_shapes.rect import Rect
from adafruit_display_text import label
from terminalio import FONT
import adafruit_imageload

from adafruit_requests import Session
from io import BytesIO
import json
import websockets

## Select display:
# ST7789
from displays.st7789 import Display_ST7789
# PicoDVI
#from displays.dvi import Display_DVI

## Select network:
# Wi-Fi
from networks.akkie_wifi import akkie_wifi as network
from akkie_wifi_config import ap_list

## Server config:
from misskey_config import domain, token, converter_url

## constっぽいゾーン
# 画面の横幅。240か320
width = 320
# 画面の縦幅。240のみ対応
height = 240
# 画面幅に応じた座標の設定
if width == 320:
    rotation = 90
    rowstart = 0
    # Diaplay pack:
    backlight = board.GP20
    leds = (board.GP26, board.GP27, board.GP28, )
    # Mini Display HAT:
    #   backlight = board.GP13
    #   leds = (board.GP2, board.GP9, board.GP8, )
    # Turn off LED on the board
    for l in leds:
        led = DigitalInOut(l)
        led.direction = Direction.OUTPUT
        led.value = 1
else:
    rotation = 180
    rowstart = 80
    backlight = board.GP20
# タイムゾーンのオフセット
UTC_OFFSET = 9
# WebSocket接続用のやつ
url = "wss://%s/streaming?i=%s" % (domain, token)
message = json.dumps({
    'type': 'connect',
    'body': {
        'channel': 'main',
        'id': 'foobar'
    }
})
# requests用のヘッダー。Connection closeしないとつぎのhttpsリクエストができないというやつ
headers = {
    "Connection": "close",
    "User-Agent": "MisskeyReactionMonitor/0.3"
}

# Setup Display
if supervisor.runtime.display:
    supervisor.runtime.display.deinit()
splash = Group()
display = Display_ST7789(splash, width=width, height=height, rowstart=rowstart, rotation=rotation, backlight=backlight)
#dvi = Display_DVI(splash)
supervisor.runtime.display = display.display

# Drawings
splash.append(Rect(0, 0, 320, 240, fill=0xAAAAAA))
label_reaction = label.Label(FONT, text="", color=0x000000, scale=1, anchored_position=(width // 2, height // 2 + 40), anchor_point=(0.5, 0))
label_username = label.Label(FONT, text="", color=0x000000, scale=1, anchored_position=(width // 2 + 20, height // 2 + 56), anchor_point=(0.5, 0))
label_time = label.Label(FONT, text="", color=0x000000, scale=1, anchored_position=(width // 2 + 20, height // 2 + 72), anchor_point=(0.5, 0))
label_status = label.Label(FONT, text="", color=0x000000, scale=1, anchored_position=(5, height-16), anchor_point=(0, 0))
splash.append(label_reaction)
splash.append(label_username)
splash.append(label_time)
splash.append(label_status)

# Network
label_status.text = "Connecting Wi-Fi network"
network = network(ap_list)
network.connect()
requests = Session(network.pool, network.ssl_context)

# 画像コンバーターAPIから画像を取得する
def get_image(url, width = 320, height = 64):
    for attempt in range(3):
        try:
            with requests.post(converter_url, json={"url": url, "width": width, "height": height}, headers=headers) as response:
                status_code = response.status_code
                if status_code >= 500:
                    raise OSError("Image converter returned HTTP %d" % status_code)
                if status_code != 200:
                    raise RuntimeError("Image converter returned HTTP %d" % status_code)
                image_data = response.content
            break
        except OSError as e:
            if attempt == 2:
                raise
            print("Image request failed (attempt %d/3): %s" % (attempt + 1, e))
            time.sleep(attempt + 1)
    del response
    data = BytesIO(image_data)
    del image_data
    gc.collect()
    return adafruit_imageload.load(data)

# Misskeyサーバーのアイコンを取得する
def get_server_icon():
    with requests.post("https://%s/api/meta" % domain, json={"detail": False}, headers=headers) as response:
        meta = response.json()
    return get_image(meta['iconUrl'], width=48, height=48)

# 自分のユーザー名を取得する
def get_my_username():
    with requests.post("https://%s/api/i" % domain, json={"i": token}) as response:
        i = response.json()
    return i['username']

# 指定した絵文字のURLを取得する
def get_emoji_url(emoji):
    with requests.post("https://%s/api/emoji" % domain, json={"name": emoji}) as response:
        data = response.json()
    return data["url"]

# ISO形式のUTCの日時データを現地の日時データに変換する
def get_datetime(isodatetime):
    t = isodatetime.split('.')[0].replace('T', '-').replace(':', '-').split('-')
    t = [int(i) for i in t]
    timestamp_utc = time.mktime(time.struct_time((t[0], t[1], t[2], t[3], t[4], t[5], 0, 0, 0)))
    timestamp_tz = timestamp_utc + UTC_OFFSET * 3600
    t = time.localtime(timestamp_tz)
    return "%04i/%02i/%02i %02i:%02i:%02i" % (t[0],t[1],t[2],t[3],t[4],t[5])

# リアクションを表示する
def show_reaction(data):
    global splash

    label_status.text = "Reaction received! Downloading images..."
    label_reaction.text = ""
    # いろいろな情報を引っ張ってくる
    host = data['body']['body']['user']['host'] if data['body']['body']['user']['host'] else domain
    user = "%s@%s" % (data['body']['body']['user']['username'], host)
    icon_url = data['body']['body']['user']['avatarUrl']
    reaction_time = get_datetime(data['body']['body']['createdAt'])

    # ユーザーと時刻は先に更新できる
    label_username.text = user
    label_time.text = reaction_time
    # 前のリアクションを消す
    if splash_count < len(splash):
        splash.pop()
        splash.pop()

    # リアクション。:がないやつはUnicodeなので除外して終了した後、:を取り除く
    reaction = data['body']['body']['reaction']
    emoji_url = ""
    if not ":" in reaction:
        unicode_emoji = "-".join("%x" % ord(char) for char in reaction.replace("\ufe0f", ""))
        emoji_url = f"https://raw.githubusercontent.com/jdecked/twemoji/refs/heads/main/assets/72x72/{unicode_emoji}.png"
    else:
        reaction = reaction.replace(':', '')
        # リアクションした人がサーバー内かサーバー外かでやり方が違う
        if host != domain:
            emojis = data['body']['body']['note']['reactionEmojis']
            emoji_url = emojis[reaction]
        else:
            emoji_url = get_emoji_url(reaction)

    # for Debug
    print("""---
User: %s
Reaction: %s
Time: %s
URL: %s
""" % (user, reaction, reaction_time, emoji_url) )

    # リアクションの絵文字の用意
    reaction_image, reaction_palette = get_image(emoji_url)
    reaction_palette.make_transparent(0)
    splash_reaction = TileGrid(reaction_image, pixel_shader=reaction_palette)
    splash_reaction.x = width // 2 - reaction_image.width // 2
    splash_reaction.y = height // 2 - reaction_image.height // 2 - 10
    # ユーザーアイコンの用意
    icon_image, icon_palette = get_image(icon_url, height=32)
    icon_palette.make_transparent(0)
    splash_icon = TileGrid(icon_image, pixel_shader=icon_palette)
    splash_icon.x = width // 2 - max(label_username.width, label_time.width) // 2 - 20
    splash_icon.y = height // 2 + 56
    # 新しいリアクションを追加
    splash.append(splash_reaction)
    splash.append(splash_icon)
    label_reaction.text = reaction
    label_status.text = ""

# サーバー情報の描画
label_status.text = "Connecting to server: %s" % domain
server_image, server_palette = get_server_icon()
server_palette.make_transparent(0)
splash_server = TileGrid(server_image, pixel_shader=server_palette, x=15, y=15)
label_title = label.Label(FONT, text="Reaction monitor\n%s@%s" % (get_my_username(), domain), color=0x000000, scale=1, x=78, y=20)
splash.append(splash_server)
splash.append(label_title)
splash_count = len(splash)

# メインループ
while True:
    try:
        wsession = websockets.Session(network.pool, ssl=network.ssl_context)
        with wsession.client(url) as ws:
            ws.send(message)
            label_status.text = "Connected to server. Waiting reaction..."
            while True:
                data = json.loads(ws.recv())
                if not 'type' in data['body']:
                    continue
                if data['body']['type'] == 'notification' and data['body']['body']['type'] == 'reaction':
                    label_status.text = ""
                    show_reaction(data)
    except OSError as e:
        print("OSError: %s" % e)
        if "[Errno 22]" in "%s"%e:
            print("Perhaps detect KeyboardInterrupt or auto reload. Exit loop.")
            break
    except Exception as e:
        label_status.text = "%s"%e