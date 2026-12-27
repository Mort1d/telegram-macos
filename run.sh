after=$HOME/after; src=$(readlink -f packages/TelegramHost/.build/debug)
if [ ! -d $after ]; then mkdir -p $after; (cd $src && find . -mindepth 1 -maxdepth 1 ! -name '*.build' ! -name '*.swiftmodule' ! -name Modules ! -name '*.product' ! -name ModuleCache ! -name index ! -name '*.yaml' ! -name '*.o' -exec cp -rL {} $after/ \; ) 2>/dev/null
cp --update=none packages/Loom/Devkit/gpui/target/release/libloom_gpui.so $after/; find core-xprojects/calls/build -name '*.so*' -exec cp --update=none -L {} $after/ \; ; fi
git log -1 --format='tree %H'; git diff --stat -- packages | tail -8; sha256sum $HOME/before/Telegram $after/Telegram | cut -c1-90
s=$(date +%s)
bash $CMD/case.sh $after after2 91 & bash $CMD/case.sh $after after3 92 & wait
echo "$(( $(date +%s) - s )) s"
