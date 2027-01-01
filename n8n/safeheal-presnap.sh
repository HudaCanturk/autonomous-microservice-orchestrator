#!/bin/sh
# Yazma oncesi konteyner durumu + n8n sqlite kopyasi.
# docker.real cagrilir; /usr/bin/docker'a donmez (dongu olmasin).
KIND="$1"
ACTION="$2"
shift 2
FLAG=/safeheal/runtime/layer_b.json
DEST=$(node -e 'const f=require("/safeheal/runtime/layer_b.json"); process.stdout.write(String(f.snapshot_dir||""))')
if [ -z "$DEST" ]; then
  exit 0
fi
ts=$(date +%s)
DIR="$DEST/write-${ts}-$$-${KIND}"
mkdir -p "$DIR" || exit 0
printf '%s\n' "$ACTION" > "$DIR/action.txt"
printf '%s\n' "$*" > "$DIR/argv.txt"
ids=$(/usr/bin/docker.real ps -aq --filter name=tasarim_proje)
if [ -n "$ids" ]; then
  # shellcheck disable=SC2086
  /usr/bin/docker.real inspect $ids > "$DIR/containers.json" 2>/dev/null || printf '%s\n' '[]' > "$DIR/containers.json"
else
  printf '%s\n' '[]' > "$DIR/containers.json"
fi
cp -f /root/.n8n/database.sqlite "$DIR/n8n.sqlite" 2>/dev/null || true
if [ -f /root/.n8n/database.sqlite-wal ]; then
  cp -f /root/.n8n/database.sqlite-wal "$DIR/n8n.sqlite-wal" 2>/dev/null || true
fi
if [ "$KIND" = blocked ]; then
  node -e 'const fs=require("fs"); const p=process.argv[1]; const a=process.argv[2]; fs.writeFileSync(p+"/blocked-write.json", JSON.stringify({action:a, reason:"tersi yok"}));' "$DEST" "$ACTION" || true
fi
exit 0
