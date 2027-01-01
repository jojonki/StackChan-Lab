#!/bin/bash
# 本体への書き込み。必ず先に、中身 16 MB を丸ごとバックアップする。
#   ./flash.sh backup    中身を保存する(本体は変わらない。数分)
#   ./flash.sh car       車のファームを書く(バックアップがなければ止まる)
#   ./flash.sh restore   バックアップを書き戻して、元のスタックチャンに戻す
# AFTER=no-reset を付けると、終わったあと本体を再起動しない(純正ソフトが首を動かすのを防ぐ)。
# ポートが自動で決まらないときは PORT=/dev/cu.usbmodemXXXX を付ける。
set -euo pipefail
cd "$(dirname "$0")"
PY="$HOME/.cache/stackchan-pio/venv/bin/python"
ESPTOOL=("$PY" -m esptool)
SAVE="$HOME/StackChan-backup"          # Wi-Fi の設定などが入りうるので、リポジトリの外に置く
SIZE=16777216
if [ -z "${PORT:-}" ]; then
  ports=(/dev/cu.usbmodem*)
  [ ${#ports[@]} -eq 1 ] && [ -e "${ports[0]}" ] || { echo "本体のポートが 1 つに決まりません: ${ports[*]}"; exit 1; }
  PORT="${ports[0]}"
fi
tool() { "${ESPTOOL[@]}" --chip esp32s3 --port "$PORT" --baud 921600 --after "${AFTER:-hard-reset}" "$@"; }
mac=$(tool read-mac | awk '/^MAC:/{m=$2} END{print m}' | tr -d ':')
[ -n "$mac" ] || { echo "本体の番号を読めません"; exit 1; }
file="$SAVE/stackchan-$mac-16MB.bin"
have() { [ -f "$file" ] && [ "$(stat -f %z "$file")" -eq $SIZE ]; }
case "${1:-}" in
  backup)
    have && { echo "もう保存してあります(上書きしません): $file"; exit 0; }
    mkdir -p "$SAVE"; chmod 700 "$SAVE"
    tool read-flash 0x0 0x1000000 "$file.part"
    [ "$(stat -f %z "$file.part")" -eq $SIZE ]
    mv "$file.part" "$file"; chmod 600 "$file"; echo "保存しました: $file" ;;
  car)
    have || { echo "先に ./flash.sh backup を実行してください"; exit 1; }
    app=.pio/build/car/firmware.bin
    [ -f "$app" ] || { echo "先にビルドしてください(README)"; exit 1; }
    # いま起動に使われている側のアプリ領域だけを書く。設定(サーボの原点など)には触らない
    slot=$("$PY" - "$file" <<'P'
import struct, sys, zlib
f = open(sys.argv[1], "rb"); seqs = []
for off in (0xD000, 0xE000):
    f.seek(off); e = f.read(32); seq, crc = struct.unpack("<I", e[:4])[0], struct.unpack("<I", e[28:])[0]
    seqs.append(seq if seq != 0xFFFFFFFF and zlib.crc32(e[:4], 0xFFFFFFFF) == crc else 0)
m = max(seqs); print("0x20000" if m == 0 or (m - 1) % 2 == 0 else "0x510000")
P
)
    echo "書き込み先: $slot"; tool write-flash "$slot" "$app"; echo "できました。元に戻すには ./flash.sh restore" ;;
  restore)
    have || { echo "この本体のバックアップがありません: $file"; exit 1; }
    tool write-flash 0x0 "$file"; echo "元に戻しました" ;;
  *) sed -n 2,8p "$0"; exit 1 ;;
esac
