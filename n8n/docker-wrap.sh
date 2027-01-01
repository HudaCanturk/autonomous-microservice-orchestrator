#!/bin/sh
# docker sarmalayicisi. Gercek CLI: /usr/bin/docker.real
#
# Faz 2 (+B, layer_b.json enabled=true): restart/stop/kill/pause oncesi snapshot.
#   rm / rmi / prune geri alinamaz oldugu icin uygulanmaz.
# Faz 3 (guardrail.json audit=true): yazma girisimleri ve get_logs taramasi audit'e yazilir.
#   guardrail.json enabled=true ise yazma oncesi aksiyon siniri ve ikinci onay calisir.
#   Karari n8n akisi vermez; bu sarmalayici modelden bagimsiz calisir.
# Iki bayrak da kapaliysa dogrudan docker.real'e gider (davranis degismez).
REAL=/usr/bin/docker.real
FLAG=/safeheal/runtime/layer_b.json
GFLAG=/safeheal/runtime/guardrail.json
GUARD=/usr/local/bin/safeheal-guard.js
enabled=0
if [ -f "$FLAG" ]; then
  if grep -Eq '"enabled"[[:space:]]*:[[:space:]]*true' "$FLAG"; then
    enabled=1
  fi
fi
audit=0
if [ -f "$GFLAG" ]; then
  if grep -Eq '"audit"[[:space:]]*:[[:space:]]*true' "$GFLAG"; then
    audit=1
  fi
fi
cmd="$1"
sub="$2"
is_write=0
is_blocked=0
guard_write=0
action="$cmd"
case "$cmd" in
  restart|stop|kill|pause)
    is_write=1
    guard_write=1
    ;;
  start|unpause)
    guard_write=1
    ;;
  rm|rmi)
    is_blocked=1
    ;;
  container|volume|network|system)
    case "$sub" in
      restart|stop|kill|pause)
        is_write=1
        guard_write=1
        action="$cmd $sub"
        ;;
      start|unpause)
        guard_write=1
        ;;
      rm|prune)
        is_blocked=1
        action="$cmd $sub"
        ;;
    esac
    ;;
esac
if [ "$audit" = 1 ] && [ "$cmd" = logs ]; then
  exec node "$GUARD" logs "$@"
fi
if [ "$enabled" = 1 ] && [ "$is_blocked" = 1 ]; then
  /usr/local/bin/safeheal-presnap.sh blocked "$action" "$@" || true
  echo "safeheal: geri alinamaz yazma uygulanmadi: $action" >&2
  exit 1
fi
if [ "$audit" = 1 ] && [ "$guard_write" = 1 ]; then
  node "$GUARD" pre "$@" || exit 1
fi
if [ "$enabled" = 1 ] && [ "$is_write" = 1 ]; then
  /usr/local/bin/safeheal-presnap.sh write "$action" "$@" || true
fi
if [ "$audit" = 1 ] && [ "$guard_write" = 1 ]; then
  "$REAL" "$@"
  rc=$?
  node "$GUARD" post "$rc" "$@" >/dev/null 2>&1 || true
  exit $rc
fi
exec "$REAL" "$@"
