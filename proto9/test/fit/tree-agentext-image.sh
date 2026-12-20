#!/usr/bin/env bash
# tree-agentext-image.sh: the image fixture builder: agent-image (fsm-image on the fake llm, carries image from the start, with images in history put there by history append); no say is ever sent.
IM_FAKE=$H/lib/llm/fake-llm
IM_ID=$(aos req "$R" kernel exec "$H/src/fsm-image") && IM_X=$R/kernel/procs/$IM_ID && obj agent-image "$IM_X"
waitfor 10 aos req "$IM_X" agent status
aos req "$IM_X" agent llm set "$IM_FAKE" fake >/dev/null 2>&1
im_has() { aos req "$1" agent ext ls | grep -qx image; }
im_media() { aos req "$1" agent history ls -a -j | grep -c '"media"'; }
# tiny valid files: a png (user entry), a gif (assistant entry), the png again (a shared copy)
IM_D=$W/im-pics; mkdir -p "$IM_D"
python3 -I -c '
import struct,zlib,sys
d=sys.argv[1]
def ch(t,b): return struct.pack(">I",len(b))+t+b+struct.pack(">I",zlib.crc32(t+b)&0xffffffff)
open(d+"/red.png","wb").write(b"\x89PNG\r\n\x1a\n"+ch(b"IHDR",struct.pack(">IIBBBBB",1,1,8,2,0,0,0))+ch(b"IDAT",zlib.compress(b"\x00\xff\x00\x00"))+ch(b"IEND",b""))
open(d+"/dot.gif","wb").write(b"GIF89a\x01\x00\x01\x00\x00\x00\x00;")
' "$IM_D"
printf 'a picture for you' | aos req "$IM_X" agent history append --role user --image "$IM_D/red.png" >/dev/null 2>&1
printf 'plain words' | aos req "$IM_X" agent history append --role user >/dev/null 2>&1
printf 'I drew these' | aos req "$IM_X" agent history append --role assistant --image "$IM_D/dot.gif" --image "$IM_D/red.png" >/dev/null 2>&1
need agent-image im_has "$IM_X"
need agent-image sh -c '[ "$(aos req "$1" agent history ls -a | wc -l)" -eq 3 ]' x "$IM_X"
need agent-image sh -c '[ "$(aos req "$1" agent history ls -a -j | grep -c "\"media\"")" -eq 2 ]' x "$IM_X"
need agent-image sh -c 'aos req "$1" agent history ls -a | grep -q "^1.user.\[image png [0-9]*B red.png\] "' x "$IM_X"
need agent-image sh -c 'aos req "$1" agent history ls -a | grep -q "^3.assistant.\[image gif [0-9]*B dot.gif\] \[image png [0-9]*B red.png\] "' x "$IM_X"
need agent-image sh -c '[ "$(ls "$1/agent/media" | wc -l)" -eq 2 ]' x "$IM_X"
need agent-image aos req "$IM_X" agent status
