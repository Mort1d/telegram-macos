#!/bin/bash
# loop.sh <name>: runs run.sh of branch lab-cmd-<name>, answers in branch lab-out-<name>
name=$1; url=https://github.com/$GITHUB_REPOSITORY; last=; idle=0
mkdir -p $HOME/lab-out; cd $HOME/lab-out; git init -q; git checkout -q -b out
git config user.name Mort1d; git config user.email 90567842+Mort1d@users.noreply.github.com
while [ $idle -lt 200 ]; do
  now=$(git ls-remote $url refs/heads/lab-cmd-$name 2>/dev/null | cut -f1)
  if [ -n "$now" ] && [ "$now" != "$last" ]; then
    last=$now; idle=0; rm -rf $HOME/lab-cmd
    git clone -q --depth 1 --branch lab-cmd-$name $url $HOME/lab-cmd || { last=; sleep 5; continue; }
    [ -f $HOME/lab-cmd/stop ] && exit 0
    rm -rf $HOME/lab-out/*; export OUT=$HOME/lab-out CMD=$HOME/lab-cmd
    echo "=== $now $(date -u +%T)"
    start=$(date +%s)
    (cd $GITHUB_WORKSPACE && env -u LAB_TOKEN timeout 3000 bash $HOME/lab-cmd/run.sh) > $HOME/lab-out/log.txt 2>&1; code=$?
    echo "exit $code after $(( $(date +%s) - start )) s, command $now" >> $HOME/lab-out/log.txt
    tail -40 $HOME/lab-out/log.txt
    git add -A; git commit -q --allow-empty -m "Lab answer $now"
    for try in 1 2 3 4 5; do git push -q --force https://x-access-token:$LAB_TOKEN@github.com/$GITHUB_REPOSITORY.git HEAD:refs/heads/lab-out-$name && break; sleep 5; done
  fi
  idle=$((idle+1)); sleep 12
done
