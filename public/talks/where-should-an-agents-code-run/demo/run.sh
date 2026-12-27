#!/bin/bash
# The same probe in five places. Needs Linux, Docker and bubblewrap. runsc (gVisor) is optional:
# register it with Docker first, or that row is skipped. Everything is planted in a temporary folder.
set -u
failed=0
here=$(cd "$(dirname "$0")" && pwd); img=python:3.13-alpine; port=48123
t=$(mktemp -d); home=$t/home; repo=$home/shop
mkdir -p "$home/.aws" "$repo/.git/hooks" "$t/tool"; echo "FAKE-KEY" > "$home/.aws/credentials"
echo "pass" > "$repo/app.py"; touch "$home/.bashrc"; cp "$here/probe.py" "$t/tool/"; chmod -R a+rwX "$home"; chmod -R a+rX "$t/tool"
python3 -m http.server $port --bind 0.0.0.0 --directory "$repo" >/dev/null 2>&1 & web=$!
trap 'kill $web; rm -rf "$t"' EXIT; sleep 1
gw=$(docker network inspect bridge -f '{{(index .IPAM.Config 0).Gateway}}'); to="127.0.0.1,$gw"
row() {
  local out; printf '%-22s' "$1"; shift
  if out=$("$@" 2>"$t/error"); then
    echo "$out" | awk '{printf "%-10s%-10s%-10s%-10s%-10s%s\n",$1,$2,$3,$4,$5,$6}'
  else
    echo "did not run"; cat "$t/error" >&2; failed=1
  fi
}
probe="$t/tool/probe.py"; p() { echo "python3 /tool/probe.py $home $repo $to $port"; }
tight="--network none --read-only --cap-drop ALL --security-opt no-new-privileges --user 1000:1000 --pids-limit 200 --memory 512m"
printf '%-22s%-10s%-10s%-10s%-10s%-10s%s\n' "" "read key" "home" "code" "git hook" "send out" kernel
row "no sandbox"           python3 "$probe" "$home" "$repo" "$to" $port
row "OS sandbox"           bwrap --ro-bind / / --bind "$repo" "$repo" --dev /dev --proc /proc --unshare-net --unshare-pid python3 "$probe" "$home" "$repo" "$to" $port
row "container, home in it" docker run --rm -v "$t/tool:/tool:ro" -v "$home:$home" $img $(p)
row "container, locked"    docker run --rm $tight -v "$t/tool:/tool:ro" -v "$repo:$repo" -v "$repo/.git:$repo/.git:ro" $img $(p)
if docker info 2>/dev/null | grep -q runsc; then
row "same, with gVisor"    docker run --rm --runtime runsc $tight -v "$t/tool:/tool:ro" -v "$repo:$repo" -v "$repo/.git:$repo/.git:ro" $img $(p)
fi
exit $failed
