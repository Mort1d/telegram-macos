# case.sh <program folder> <name> <display>: both scenarios in a fresh made-up account
prog=$1; name=$2; export DISPLAY=:$3
Xvfb :$3 -screen 0 1280x860x24 >/dev/null 2>&1 & X=$!; sleep 2
R=$HOME/run-$name; rm -rf $R; mkdir -p $R/home $R/sample
(cd $prog && HOME=$R/home XDG_CONFIG_HOME=$R/home/.config VK_DRIVER_FILES=$(ls /usr/share/vulkan/icd.d/lvp_icd*.json | head -1) \
  LD_LIBRARY_PATH=$prog:/opt/swift-6.4.4-RELEASE-ubuntu24.04/usr/lib/swift/linux exec ./Telegram --root $R/root --sample $R/sample --day --size 1200x800 > $OUT/app-$name.txt 2>&1) & 
for i in $(seq 1 90); do W=$(xdotool search --onlyvisible --name Telegram 2>/dev/null | head -1); [ -n "$W" ] && break; sleep 1; done
shot() { import -window root $OUT/$name-$1.png 2>/dev/null; }
click() { xdotool mousemove $1 $2; sleep 0.4; xdotool click ${3:-1}; sleep ${4:-1.5}; }
for i in $(seq 1 70); do # the avatar of the second chat is there
  c=$(import -window root -crop 1x1+75+205 -depth 8 rgb:- 2>/dev/null | od -An -tu1 | awk '{print ($3-$1>40)?"ready":"no"}'); [ "$c" = ready ] && break; sleep 1.5
done
echo "$name: the list after $i checks"; sleep 6; shot 0-list
click 200 225 1 8; click 460 126 3 3; click 525 240 1 5; click 640 253 1 7; xdotool type --delay 50 "see you there"; sleep 1.5; xdotool key Return; sleep 3; shot 1-confirm
click 717 502 1 5; shot 2-paid
click 200 225 1 5; click 460 126 3 3; click 525 240 1 4; click 640 349 1 6; xdotool type --delay 50 "see you there"; sleep 1.5
click 1208 798 3 2.5; click 1010 747 1 4; click 746 447 1 2.5; click 801 495 1 2; shot 3-every-day; click 640 502 1 6; shot 4-scheduled
pkill -P $! 2>/dev/null; kill $(pgrep -f "run-$name/root") 2>/dev/null; sleep 1; kill $X
echo "$name done"
