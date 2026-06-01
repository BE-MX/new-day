#!/usr/bin/env sh
set -eu

NEWDAY_HOME="${NEWDAY_HOME:-./data/newday}"
BACKUP_ROOT="${NEWDAY_BACKUP_ROOT:-./backups}"
STAMP="$(date +%Y%m%d-%H%M%S)"
TARGET_DIR="$BACKUP_ROOT/$STAMP"
ARCHIVE="$BACKUP_ROOT/newday-backup-$STAMP.tar.gz"

mkdir -p "$TARGET_DIR"
mkdir -p "$BACKUP_ROOT"

DB_PATH="$NEWDAY_HOME/database/newday.sqlite"
OBJECTS_DIR="$NEWDAY_HOME/storage/objects"

if [ -f "$DB_PATH" ]; then
  mkdir -p "$TARGET_DIR/database"
  if command -v sqlite3 >/dev/null 2>&1; then
    sqlite3 "$DB_PATH" ".backup '$TARGET_DIR/database/newday.sqlite'"
  else
    cp "$DB_PATH" "$TARGET_DIR/database/newday.sqlite"
    [ -f "$DB_PATH-wal" ] && cp "$DB_PATH-wal" "$TARGET_DIR/database/newday.sqlite-wal"
    [ -f "$DB_PATH-shm" ] && cp "$DB_PATH-shm" "$TARGET_DIR/database/newday.sqlite-shm"
  fi
fi

if [ -d "$OBJECTS_DIR" ]; then
  mkdir -p "$TARGET_DIR/storage"
  cp -R "$OBJECTS_DIR" "$TARGET_DIR/storage/"
fi

tar -czf "$ARCHIVE" -C "$TARGET_DIR" .
rm -rf "$TARGET_DIR"

echo "$ARCHIVE"

