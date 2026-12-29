======================== SCRIPT:===================================
#!/bin/bash

# === CONFIG ===
MONGO_CONTAINER="mongodb1"
MONGO_USER="root"
MONGO_PASS="rootpassword"
AUTH_DB="admin"
BACKUP_DIR="/root/echoadd"
FULL_DIR="$BACKUP_DIR/full"
OPLOG_DIR="$BACKUP_DIR/oplog"
LOG_FILE="$BACKUP_DIR/logs/mongo_backup_$(date +%Y%m%d).log"
USER_LOG_FILE="$BACKUP_DIR/logs/user_activity.log"
DAYS_TO_KEEP=14

mkdir -p "$FULL_DIR" "$OPLOG_DIR" "$(dirname "$LOG_FILE")"

# === LOGGING FUNCTIONS ===
log() {
  echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

track_user() {
  echo "[$(date +'%Y-%m-%d %H:%M:%S')] User: $(whoami) | Action: $1" >> "$USER_LOG_FILE"
}

banner() {
  echo -e "\n========== $1 ==========\n"
}

# === FULL BACKUP ===
full_backup() {
  TIMESTAMP=$(date +%Y%m%d%H%M)
  FILE="$FULL_DIR/full_backup_$TIMESTAMP.gz"

  banner "STARTING FULL BACKUP"
  track_user "FULL BACKUP started"

  log "Starting full backup..."
  docker exec "$MONGO_CONTAINER" mongodump \
    -u "$MONGO_USER" -p "$MONGO_PASS" \
    --authenticationDatabase "$AUTH_DB" \
    --archive="/data/full_backup.gz" \
    --gzip --oplog

  docker cp "$MONGO_CONTAINER":/data/full_backup.gz "$FILE"
  docker exec "$MONGO_CONTAINER" rm /data/full_backup.gz
  log "Full backup completed: $FILE"

  banner "FULL BACKUP COMPLETE"
  track_user "FULL BACKUP completed"
}

# === INCREMENTAL BACKUP ===
incremental_backup() {
  TIMESTAMP=$(date +%Y%m%d%H%M)
  FILE="$OPLOG_DIR/oplog_backup_$TIMESTAMP.gz"

  banner "STARTING INCREMENTAL BACKUP"
  track_user "INCREMENTAL BACKUP started"

  log "Starting incremental (oplog) backup..."
  docker exec "$MONGO_CONTAINER" mongodump \
    -u "$MONGO_USER" -p "$MONGO_PASS" \
    --authenticationDatabase "$AUTH_DB" \
    --oplog \
    --archive="/data/oplog_backup.gz" \
    --gzip

  docker cp "$MONGO_CONTAINER":/data/oplog_backup.gz "$FILE"
  docker exec "$MONGO_CONTAINER" rm /data/oplog_backup.gz
  log "Incremental backup completed: $FILE"

  banner "INCREMENTAL BACKUP COMPLETE"
  track_user "INCREMENTAL BACKUP completed"
}

# === RESTORE ===
restore_to_point() {
  FULL_BACKUP=$1
  OPLOG_BACKUP=$2

  if [[ -z "$FULL_BACKUP" || -z "$OPLOG_BACKUP" ]]; then
    log "Usage: restore_to_point <full_backup.gz> <oplog_backup.gz>"
    exit 1
  fi

  banner "STARTING POINT-IN-TIME RESTORE"
  track_user "RESTORE started using $FULL_BACKUP and $OPLOG_BACKUP"

  log "Restoring full backup: $FULL_BACKUP"
  docker cp "$FULL_BACKUP" "$MONGO_CONTAINER":/data/full_restore.gz
  docker exec "$MONGO_CONTAINER" mongorestore \
    -u "$MONGO_USER" -p "$MONGO_PASS" \
    --authenticationDatabase "$AUTH_DB" \
    --archive="/data/full_restore.gz" \
    --gzip --drop
  docker exec "$MONGO_CONTAINER" rm /data/full_restore.gz

  log "Replaying oplog backup: $OPLOG_BACKUP"
  docker cp "$OPLOG_BACKUP" "$MONGO_CONTAINER":/data/oplog_restore.gz
  docker exec "$MONGO_CONTAINER" mongorestore \
    -u "$MONGO_USER" -p "$MONGO_PASS" \
    --authenticationDatabase "$AUTH_DB" \
    --archive="/data/oplog_restore.gz" \
    --gzip --oplogReplay
  docker exec "$MONGO_CONTAINER" rm /data/oplog_restore.gz

  banner "POINT-IN-TIME RESTORE COMPLETE"
  track_user "RESTORE completed"
}

# === CLEANUP ===
cleanup_old_backups() {
  banner "CLEANING OLD BACKUPS"
  track_user "CLEANUP initiated"

  log "Cleaning up files older than $DAYS_TO_KEEP days..."
  find "$FULL_DIR" "$OPLOG_DIR" -type f -mtime +$DAYS_TO_KEEP -exec rm -v {} \; | tee -a "$LOG_FILE"
  log "Cleanup complete."

  banner "CLEANUP COMPLETE"
  track_user "CLEANUP completed"
}

# === MENU ===
case "$1" in
  full)
    full_backup
    ;;
  incr)
    incremental_backup
    ;;
  restore)
    restore_to_point "$2" "$3"
    ;;
  cleanup)
    cleanup_old_backups
    ;;
  *)
    echo -e "\nUsage: $0 {full|incr|restore <full.gz> <oplog.gz>|cleanup}\n"
    ;;
esac
