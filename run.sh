export TELEGRAM_ENGINE=$HOME/engine LD_LIBRARY_PATH=$HOME/engine/native/target/release
echo "the tests that are built: sources of loom c9d51eb3 without the change"
for i in 1 2; do swift test --skip-build --package-path packages/ChatUI --scratch-path $HOME/chatui --filter "testGiftRichTextsInteractionsPillHitTestingAndBubbleTail" > $OUT/gift-$i.txt 2>&1; echo "exit $?"; grep -E "error:|' (failed|passed) \(" $OUT/gift-$i.txt | sed 's#/home/runner/work/telegram-macos/telegram-macos/##' | cut -c1-260; done
