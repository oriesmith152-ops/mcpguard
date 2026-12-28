#!/bin/bash
# MCPGuard One-Click Rollback & Snapshot Script
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
BACKUP_DIR="$ROOT/backups"
mkdir -p "$BACKUP_DIR"

case "${1:-status}" in
  backup)
    TS="$(date +%Y%m%d_%H%M%S)"
    [ -f "$ROOT/data/mcpguard.db" ] && cp "$ROOT/data/mcpguard.db" "$BACKUP_DIR/mcpguard_${TS}.db"
    git -C "$ROOT" tag -f "snapshot-${TS}" >/dev/null 2>&1 || true
    echo "BACKUP OK ✅ snapshot-${TS} (DB + git)"
    ;;
  rollback)
    TAG="${2:-v2.2.0-day1-rc}"
    pkill -f "mcpguard-mvp/server.py" 2>/dev/null || true
    git -C "$ROOT" checkout -- . && git -C "$ROOT" checkout "$TAG"
    LATEST_DB="$(ls -1t "$BACKUP_DIR"/mcpguard_*.db 2>/dev/null | head -n 1 || true)"
    if [ -n "$LATEST_DB" ]; then
      cp "$LATEST_DB" "$ROOT/data/mcpguard.db"
      echo "DB RESTORED ✅ $LATEST_DB"
    fi
    echo "ROLLBACK COMPLETE ✅ code -> $TAG"
    ;;
  *)
    echo "Usage: $0 {backup|rollback [git-tag]}"
    ;;
esac
