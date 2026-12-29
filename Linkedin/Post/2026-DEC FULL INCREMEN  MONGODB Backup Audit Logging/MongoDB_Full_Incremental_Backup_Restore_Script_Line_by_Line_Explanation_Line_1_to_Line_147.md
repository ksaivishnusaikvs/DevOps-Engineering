
Explain my complete code (up to 147 lines) from Line 1 to the last line without skipping any line.

For **EVERY LINE**, strictly follow this exact format: 1 to 143&#x20;

For **EVERY LINE**, strictly follow this exact format: &#x20;

**Your 8 questions are enough:**

1. **WHAT**
2. **WHY**
3. **HOW (include execution flow)**
4. **WHERE**
5. **WHEN**
6. **IF REMOVED**
7. **INPUT / OUTPUT**
8. **DEPENDENCY**

## 1\. Configuration and variables

### Line 1

```bash
#!/bin/bash
```

1. **WHAT\:** Defines the Bash interpreter.
2. **WHY\:** Tells Linux to execute this file using Bash.
3. **HOW\:** Linux reads the shebang when you execute `./mongo_backup.sh`\.
4. **WHERE\:** First line of the script.
5. **WHEN\:** When the script starts.
6. **IF REMOVED\:** Linux may use a different interpreter or fail to execute it directly.
7. **INPUT / OUTPUT\:** Input: script file. Output: Bash execution.
8. **DEPENDENCY\:** Bash installed on Linux.

### Line 2

```bash
# === CONFIG ===
```

1. **WHAT\:** Configuration section comment.
2. **WHY\:** Identifies where configuration begins.
3. **HOW\:** Bash ignores comment text.
4. **WHERE\:** Above configuration variables.
5. **WHEN\:** During script reading.
6. **IF REMOVED\:** No functional impact.
7. **INPUT / OUTPUT\:** No input or output.
8. **DEPENDENCY\:** Bash comment syntax.

### Line 3

```bash
MONGO_CONTAINER="mongodb1"
```

1. **WHAT\:** Stores the Docker container name.
2. **WHY\:** Avoids repeating the container name throughout the script.
3. **HOW\:** Other commands reference `$MONGO_CONTAINER`\.
4. **WHERE\:** Linux shell variable.
5. **WHEN\:** Whenever Docker commands execute.
6. **IF REMOVED\:** Commands using this variable receive an empty container name.
7. **INPUT / OUTPUT\:** Input: `mongodb1`\. Output: variable containing the name.
8. **DEPENDENCY\:** Docker container must exist and be accessible.

### Line 4

```bash
MONGO_USER="root"
```

1. **WHAT\:** MongoDB username.
2. **WHY\:** Authenticates backup and restore operations.
3. **HOW\:** Passed through `-u "$MONGO_USER"`\.
4. **WHERE\:** Linux shell environment of this script.
5. **WHEN\:** During database authentication.
6. **IF REMOVED\:** MongoDB commands receive an empty username.
7. **INPUT / OUTPUT\:** Input: username. Output: username variable.
8. **DEPENDENCY\:** MongoDB user must exist.

### Line 5

```bash
MONGO_PASS="rootpassword"
```

1. **WHAT\:** MongoDB password.
2. **WHY\:** Allows authenticated database access.
3. **HOW\:** Passed through `-p "$MONGO_PASS"`\.
4. **WHERE\:** Script configuration.
5. **WHEN\:** Backup and restore authentication.
6. **IF REMOVED\:** Authentication will likely fail.
7. **INPUT / OUTPUT\:** Input: password. Output: password variable.
8. **DEPENDENCY\:** Matching MongoDB credentials.

**Production note\:** Hardcoding credentials is unsafe. Use Docker secrets or a protected configuration file. Also, command-line passwords may be visible in process information.

### Line 6

```bash
AUTH_DB="admin"
```

1. **WHAT\:** Defines the authentication database.
2. **WHY\:** MongoDB users are authenticated against the database where their credentials are defined.
3. **HOW\:** Passed using `--authenticationDatabase`\.
4. **WHERE\:** MongoDB authentication configuration.
5. **WHEN\:** Every authenticated MongoDB operation.
6. **IF REMOVED\:** MongoDB tools may use their default authentication database, causing authentication failure.
7. **INPUT / OUTPUT\:** Input: `admin`\. Output: authentication database setting.
8. **DEPENDENCY\:** MongoDB authentication configuration.

### Line 7

```bash
BACKUP_DIR="/root/echoadd"
```

1. **WHAT\:** Defines the main backup directory.
2. **WHY\:** Keeps backup files in one location.
3. **HOW\:** Other directory variables are constructed from it.
4. **WHERE\:** Linux filesystem.
5. **WHEN\:** During backup, restore and cleanup.
6. **IF REMOVED\:** Dependent directory paths become incorrect.
7. **INPUT / OUTPUT\:** Input: directory path. Output: base backup location.
8. **DEPENDENCY\:** Linux filesystem permissions.

### Line 8

```bash
FULL_DIR="$BACKUP_DIR/full"
```

1. **WHAT\:** Defines the full backup directory.
2. **WHY\:** Separates full backups from other backup files.
3. **HOW\:** Expands `$BACKUP_DIR` and appends `/full`\.
4. **WHERE\:** `/root/echoadd/full`\.
5. **WHEN\:** Full backup and cleanup operations.
6. **IF REMOVED\:** Full backup commands cannot correctly reference their destination.
7. **INPUT / OUTPUT\:** Input: base directory. Output: full backup path.
8. **DEPENDENCY\:** `BACKUP_DIR`\.

### Line 9

```bash
OPLOG_DIR="$BACKUP_DIR/oplog"
```

1. **WHAT\:** Defines the oplog backup directory.
2. **WHY\:** Keeps oplog archives separate.
3. **HOW\:** Appends `/oplog` to the main directory.
4. **WHERE\:** `/root/echoadd/oplog`\.
5. **WHEN\:** Oplog backup and cleanup operations.
6. **IF REMOVED\:** Oplog archive destination becomes unavailable.
7. **INPUT / OUTPUT\:** Input: base directory. Output: oplog path.
8. **DEPENDENCY\:** `BACKUP_DIR`\.

### Line 10

```bash
LOG_FILE="$BACKUP_DIR/logs/mongo_backup_$(date +%Y%m%d).log"
```

1. **WHAT\:** Creates a date-based log filename.
2. **WHY\:** Separates logs by calendar day.
3. **HOW\:** `date +%Y%m%d` generates a date such as `20261229`\.
4. **WHERE\:** `/root/echoadd/logs/`\.
5. **WHEN\:** When the script initializes.
6. **IF REMOVED\:** The `log` function will not have its intended log destination.
7. **INPUT / OUTPUT\:** Input: current date. Output: daily log path.
8. **DEPENDENCY\:** `BACKUP_DIR`, Linux `date` command.

Example\:

```text
/root/echoadd/logs/mongo_backup_20261229.log
```

### Line 11

```bash
USER_LOG_FILE="$BACKUP_DIR/logs/user_activity.log"
```

1. **WHAT\:** Defines the user activity log.
2. **WHY\:** Records who initiated backup, restore and cleanup operations.
3. **HOW\:** `track_user` writes activity into this file.
4. **WHERE\:** `/root/echoadd/logs/user_activity.log`\.
5. **WHEN\:** When an activity is recorded.
6. **IF REMOVED\:** User activity tracking cannot write to its intended file.
7. **INPUT / OUTPUT\:** Input: base directory. Output: activity log path.
8. **DEPENDENCY\:** `BACKUP_DIR`, Linux filesystem.

### Line 12

```bash
DAYS_TO_KEEP=14
```

1. **WHAT\:** Sets the backup retention period.
2. **WHY\:** Prevents unlimited accumulation of old backup files.
3. **HOW\:** Cleanup uses this value with `find -mtime`\.
4. **WHERE\:** Script configuration.
5. **WHEN\:** During cleanup.
6. **IF REMOVED\:** Cleanup will receive an empty retention value.
7. **INPUT / OUTPUT\:** Input: `14`\. Output: retention setting.
8. **DEPENDENCY\:** Linux `find` command.

**Important\:** `-mtime +14` does not mean precisely 14 × 24 hours. It uses rounded-down age calculations and generally selects files at least 15 full 24-hour periods old.

### Line 13

```bash
mkdir -p "$FULL_DIR" "$OPLOG_DIR" "$(dirname "$LOG_FILE")"
```

1. **WHAT\:** Creates the required directories.
2. **WHY\:** Ensures backup and log destinations exist.
3. **HOW\:** `mkdir -p` creates missing directories without failing when they already exist. `dirname` extracts the log directory.
4. **WHERE\:** Linux filesystem under `/root/echoadd`\.
5. **WHEN\:** Every time the script starts.
6. **IF REMOVED\:** Backup and logging operations can fail if directories do not exist.
7. **INPUT / OUTPUT\:** Input: three directory paths. Output: created directories.
8. **DEPENDENCY\:** `mkdir`, `dirname`, filesystem permissions.

Example result\:

```text
/root/echoadd/
├── full/
├── oplog/
└── logs/
    ├── mongo_backup_20261229.log
    └── user_activity.log
```

### Line 14

```bash
# === LOGGING FUNCTIONS ===
```

1. **WHAT\:** Section comment.
2. **WHY\:** Separates logging functions from configuration.
3. **HOW\:** Bash ignores the comment.
4. **WHERE\:** Before logging functions.
5. **WHEN\:** Script parsing.
6. **IF REMOVED\:** No functional impact.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

## 2\. Logging functions

### Line 15

```bash
log() {
```

1. **WHAT\:** Declares a function named `log`\.
2. **WHY\:** Provides reusable logging functionality.
3. **HOW\:** Bash registers the function for later execution.
4. **WHERE\:** Script function definitions.
5. **WHEN\:** When another command calls `log`\.
6. **IF REMOVED\:** Calls to `log` fail.
7. **INPUT / OUTPUT\:** Input: function argument. Output: logging operation.
8. **DEPENDENCY\:** Bash functions.

### Line 16

```bash
echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
```

1. **WHAT\:** Prints a timestamped message and appends it to the log.
2. **WHY\:** Maintains a record of script activity.
3. **HOW\:** `date` generates the timestamp, `$1` supplies the message, and `tee -a` writes to both terminal and file.
4. **WHERE\:** Terminal and daily log file.
5. **WHEN\:** Whenever `log "message"` is executed.
6. **IF REMOVED\:** Messages will not be recorded by this function.
7. **INPUT / OUTPUT\:** Input: message. Output: timestamped terminal and log entry.
8. **DEPENDENCY\:** `date`, `echo`, `tee`, `LOG_FILE`\.

Example\:

```text
[2026-12-29 23:19:00] Starting full backup...
```

### Line 17

```bash
}
```

1. **WHAT\:** Ends the `log` function.
2. **WHY\:** Defines the end of its function body.
3. **HOW\:** Bash recognizes the closing brace.
4. **WHERE\:** After the logging command.
5. **WHEN\:** During script parsing.
6. **IF REMOVED\:** The function definition becomes syntactically incomplete.
7. **INPUT / OUTPUT\:** No direct input or output.
8. **DEPENDENCY\:** Bash function syntax.

### Line 18

```bash
track_user() {
```

1. **WHAT\:** Declares a user activity tracking function.
2. **WHY\:** Records actions performed by the script operator.
3. **HOW\:** The function accepts an activity description as `$1`\.
4. **WHERE\:** Script function definitions.
5. **WHEN\:** Whenever backup, restore or cleanup calls it.
6. **IF REMOVED\:** Activity tracking calls fail.
7. **INPUT / OUTPUT\:** Input: activity description. Output: audit log entry.
8. **DEPENDENCY\:** Bash.

### Line 19

```bash
echo "[$(date +'%Y-%m-%d %H:%M:%S')] User: $(whoami) | Action: $1" >> "$USER_LOG_FILE"
```

1. **WHAT\:** Writes the current operating-system username and activity into the audit log.
2. **WHY\:** Helps identify which Linux account initiated an operation.
3. **HOW\:** `whoami` identifies the effective user; `>>` appends the record.
4. **WHERE\:** `/root/echoadd/logs/user_activity.log`\.
5. **WHEN\:** Whenever `track_user` is called.
6. **IF REMOVED\:** No user activity record is generated.
7. **INPUT / OUTPUT\:** Input: activity description and Linux username. Output: audit record.
8. **DEPENDENCY\:** `date`, `whoami`, `USER_LOG_FILE`\.

Example\:

```text
[2026-12-29 23:19:00] User: root | Action: FULL BACKUP started
```

**Security limitation\:** This records the effective Linux user, not necessarily the original person. It does not identify the human who used `sudo`, nor does it capture the MongoDB username or source IP.

### Line 20

```bash
}
```

1. **WHAT\:** Closes `track_user`\.
2. **WHY\:** Finishes the function definition.
3. **HOW\:** Bash recognizes the closing brace.
4. **WHERE\:** After the audit logging command.
5. **WHEN\:** During script parsing.
6. **IF REMOVED\:** Function syntax becomes invalid.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

### Line 21

```bash
banner() {
```

1. **WHAT\:** Declares a banner display function.
2. **WHY\:** Makes terminal output easier to read.
3. **HOW\:** Accepts a heading through `$1`\.
4. **WHERE\:** Script function definitions.
5. **WHEN\:** When backup or restore starts or finishes.
6. **IF REMOVED\:** Calls to `banner` fail.
7. **INPUT / OUTPUT\:** Input: heading. Output: formatted terminal heading.
8. **DEPENDENCY\:** Bash.

### Line 22

```bash
echo -e "\n========== $1 ==========\n"
```

1. **WHAT\:** Prints a heading surrounded by separator characters.
2. **WHY\:** Visually distinguishes different operations.
3. **HOW\:** `-e` interprets `\n` as newline characters.
4. **WHERE\:** Terminal.
5. **WHEN\:** Whenever `banner` is called.
6. **IF REMOVED\:** The function produces no visible heading.
7. **INPUT / OUTPUT\:** Input: heading. Output: formatted text.
8. **DEPENDENCY\:** `echo`\.

### Line 23

```bash
}
```

1. **WHAT\:** Ends the banner function.
2. **WHY\:** Completes the function definition.
3. **HOW\:** Bash parses the closing brace.
4. **WHERE\:** After the banner command.
5. **WHEN\:** Script parsing.
6. **IF REMOVED\:** Syntax error.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

## 3\. Full backup function

### Line 24

```bash
# === FULL BACKUP ===
```

1. **WHAT\:** Section comment.
2. **WHY\:** Identifies the full backup operation.
3. **HOW\:** Bash ignores it.
4. **WHERE\:** Above `full_backup`\.
5. **WHEN\:** Script parsing.
6. **IF REMOVED\:** No functional impact.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

### Line 25

```bash
full_backup() {
```

1. **WHAT\:** Defines the full backup function.
2. **WHY\:** Groups all full backup commands into one reusable operation.
3. **HOW\:** The menu invokes it using `full_backup`\.
4. **WHERE\:** Script function definitions.
5. **WHEN\:** When the user runs `./mongo_backup.sh full`\.
6. **IF REMOVED\:** The `full` menu option cannot work.
7. **INPUT / OUTPUT\:** Input: no arguments required. Output: full backup archive.
8. **DEPENDENCY\:** Bash, Docker, MongoDB Database Tools.

### Line 26

```bash
TIMESTAMP=$(date +%Y%m%d%H%M)
```

1. **WHAT\:** Generates a timestamp for the backup filename.
2. **WHY\:** Prevents ordinary backups from overwriting each other.
3. **HOW\:** Command substitution executes `date`\.
4. **WHERE\:** Linux shell variable.
5. **WHEN\:** At the beginning of each full backup.
6. **IF REMOVED\:** The filename will have an empty timestamp.
7. **INPUT / OUTPUT\:** Input: current date and time. Output: timestamp.
8. **DEPENDENCY\:** Linux `date`\.

Example\:

```text
202612292319
```

### Line 27

```bash
FILE="$FULL_DIR/full_backup_$TIMESTAMP.gz"
```

1. **WHAT\:** Constructs the full backup filename.
2. **WHY\:** Gives every archive a predictable location and name.
3. **HOW\:** Combines the full backup directory, filename and timestamp.
4. **WHERE\:** `/root/echoadd/full/`\.
5. **WHEN\:** Before running `mongodump`\.
6. **IF REMOVED\:** Subsequent commands will not know the intended destination.
7. **INPUT / OUTPUT\:** Input: directory and timestamp. Output: full archive path.
8. **DEPENDENCY\:** `FULL_DIR`, `TIMESTAMP`\.

### Line 28

```bash
banner "STARTING FULL BACKUP"
```

1. **WHAT\:** Displays the full backup starting message.
2. **WHY\:** Informs the operator that the backup process is beginning.
3. **HOW\:** Calls the `banner` function.
4. **WHERE\:** Terminal.
5. **WHEN\:** At the beginning of `full_backup`\.
6. **IF REMOVED\:** Backup still works, but the heading disappears.
7. **INPUT / OUTPUT\:** Input: heading text. Output: terminal banner.
8. **DEPENDENCY\:** `banner`\.

### Line 29

```bash
track_user "FULL BACKUP started"
```

1. **WHAT\:** Records the start of the full backup.
2. **WHY\:** Provides an audit trail.
3. **HOW\:** Calls `track_user` with a description.
4. **WHERE\:** User activity log.
5. **WHEN\:** Before MongoDB backup begins.
6. **IF REMOVED\:** Backup works, but its start is not recorded.
7. **INPUT / OUTPUT\:** Input: activity message. Output: audit entry.
8. **DEPENDENCY\:** `track_user`\.

### Line 30

```bash
log "Starting full backup..."
```

1. **WHAT\:** Logs the beginning of the backup operation.
2. **WHY\:** Helps operators understand the execution sequence.
3. **HOW\:** Calls the `log` function.
4. **WHERE\:** Terminal and daily backup log.
5. **WHEN\:** Immediately before `mongodump`\.
6. **IF REMOVED\:** The start message is missing from the daily log.
7. **INPUT / OUTPUT\:** Input: message. Output: log entry.
8. **DEPENDENCY\:** `log`\.

### Line 31

```bash
docker exec "$MONGO_CONTAINER" mongodump \
```

1. **WHAT\:** Starts the MongoDB dump command inside the Docker container.
2. **WHY\:** Performs the database backup from the container where MongoDB tools are available.
3. **HOW\:** `docker exec` executes `mongodump` inside `mongodb1`\. The trailing `\` continues the command on the next line.
4. **WHERE\:** Docker container `mongodb1`\.
5. **WHEN\:** During full backup.
6. **IF REMOVED\:** No MongoDB dump is performed.
7. **INPUT / OUTPUT\:** Input: container name and dump command. Output: MongoDB dump process.
8. **DEPENDENCY\:** Docker daemon, running container, `mongodump`\.

### Line 32

```bash
-u "$MONGO_USER" -p "$MONGO_PASS" \
```

1. **WHAT\:** Supplies MongoDB authentication credentials.
2. **WHY\:** Allows the dump tool to access protected databases.
3. **HOW\:** `-u` specifies the username and `-p` specifies the password.
4. **WHERE\:** Inside the `mongodump` command.
5. **WHEN\:** During authentication.
6. **IF REMOVED\:** If authentication is enabled, the dump may fail.
7. **INPUT / OUTPUT\:** Input: username and password. Output: authenticated connection attempt.
8. **DEPENDENCY\:** MongoDB credentials and `mongodump`\.

### Line 33

```bash
--authenticationDatabase "$AUTH_DB" \
```

1. **WHAT\:** Specifies the database containing the user's authentication credentials.
2. **WHY\:** MongoDB needs to know where to authenticate the user.
3. **HOW\:** Passes `admin` to the dump utility.
4. **WHERE\:** MongoDB connection parameters.
5. **WHEN\:** During authentication.
6. **IF REMOVED\:** Authentication may use the wrong default database.
7. **INPUT / OUTPUT\:** Input: `admin`\. Output: authentication database selection.
8. **DEPENDENCY\:** MongoDB authentication configuration.

### Line 34

```bash
--archive="/data/full_backup.gz" \
```

1. **WHAT\:** Specifies the archive output location inside the container.
2. **WHY\:** Saves the dump as one archive instead of creating many separate files.
3. **HOW\:** `mongodump` writes its archive to `/data/full_backup.gz`\.
4. **WHERE\:** Inside the Docker container.
5. **WHEN\:** During the dump.
6. **IF REMOVED\:** The dump output may go to standard output instead of the intended archive.
7. **INPUT / OUTPUT\:** Input: archive path. Output: archive file.
8. **DEPENDENCY\:** Writable `/data` directory inside the container.

### Line 35

```bash
--gzip --oplog
```

1. **WHAT\:** Enables compression and includes oplog information in the dump.
2. **WHY\:** Compression reduces storage requirements; oplog information supports consistent backup recovery.
3. **HOW\:** `--gzip` compresses archive data. `--oplog` captures operations needed for a consistent replica-set dump.
4. **WHERE\:** MongoDB dump process.
5. **WHEN\:** During the full backup.
6. **IF REMOVED\:** Without `--gzip`, the archive is not gzip-compressed. Without `--oplog`, oplog-based consistency and replay support are lost.
7. **INPUT / OUTPUT\:** Input: database data and oplog. Output: compressed archive.
8. **DEPENDENCY\:** MongoDB Database Tools and a supported replica-set configuration.

**Important\:** `--oplog` requires a replica set. It is not a general-purpose option for a standalone MongoDB server.

### Line 36

```bash
docker cp "$MONGO_CONTAINER":/data/full_backup.gz "$FILE"
```

1. **WHAT\:** Copies the archive from the Docker container to the Linux host.
2. **WHY\:** Keeps the backup outside the container.
3. **HOW\:** `docker cp` transfers the file from the container filesystem to the host filesystem.
4. **WHERE\:** From `/data/full_backup.gz` inside `mongodb1` to `/root/echoadd/full/`\.
5. **WHEN\:** After `mongodump` completes.
6. **IF REMOVED\:** The archive remains inside the container and is not saved in the host backup directory.
7. **INPUT / OUTPUT\:** Input: container archive. Output: host archive.
8. **DEPENDENCY\:** Docker, source archive, writable host destination.

### Line 37

```bash
docker exec "$MONGO_CONTAINER" rm /data/full_backup.gz
```

1. **WHAT\:** Deletes the temporary archive inside the container.
2. **WHY\:** Avoids retaining an unnecessary duplicate inside the container.
3. **HOW\:** Runs Linux `rm` inside Docker.
4. **WHERE\:** `/data/full_backup.gz` inside `mongodb1`\.
5. **WHEN\:** After copying the archive to the host.
6. **IF REMOVED\:** Temporary archive files accumulate inside the container.
7. **INPUT / OUTPUT\:** Input: temporary file path. Output: deleted temporary file.
8. **DEPENDENCY\:** Docker, Linux `rm`, correct container permissions.

### Line 38

```bash
log "Full backup completed: $FILE"
```

1. **WHAT\:** Logs the completion message and archive location.
2. **WHY\:** Gives the operator a record of the backup destination.
3. **HOW\:** Calls `log` with the value of `$FILE`\.
4. **WHERE\:** Terminal and daily log.
5. **WHEN\:** After the copy and temporary-file deletion commands.
6. **IF REMOVED\:** No completion message is written.
7. **INPUT / OUTPUT\:** Input: backup path. Output: log entry.
8. **DEPENDENCY\:** `log`, `FILE`\.

**Production warning\:** This message can be misleading. Your script does not check whether `mongodump` or `docker cp` succeeded. A failed backup can still reach this line.

### Line 39

```bash
banner "FULL BACKUP COMPLETE"
```

1. **WHAT\:** Displays the full backup completion banner.
2. **WHY\:** Gives a clear visual indication that the function reached its final stage.
3. **HOW\:** Calls `banner`\.
4. **WHERE\:** Terminal.
5. **WHEN\:** At the end of the full backup function.
6. **IF REMOVED\:** No completion banner appears.
7. **INPUT / OUTPUT\:** Input: heading. Output: terminal banner.
8. **DEPENDENCY\:** `banner`\.

### Line 40

```bash
track_user "FULL BACKUP completed"
```

1. **WHAT\:** Records the full backup completion event.
2. **WHY\:** Creates a record of the operation's reported completion.
3. **HOW\:** Calls `track_user`\.
4. **WHERE\:** User activity log.
5. **WHEN\:** At the end of the backup function.
6. **IF REMOVED\:** The completion event is not recorded.
7. **INPUT / OUTPUT\:** Input: activity message. Output: audit entry.
8. **DEPENDENCY\:** `track_user`\.

### Line 41

```bash
}
```

1. **WHAT\:** Closes the full backup function.
2. **WHY\:** Marks the end of the function.
3. **HOW\:** Bash finishes the function body.
4. **WHERE\:** Immediately after the completion tracking.
5. **WHEN\:** During script parsing and function execution.
6. **IF REMOVED\:** Syntax errors can occur.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

## 4\. Incremental / oplog backup function

### Line 42

```bash
# === INCREMENTAL BACKUP ===
```

1. **WHAT\:** Section comment for incremental backup.
2. **WHY\:** Separates the oplog backup section.
3. **HOW\:** Bash ignores the comment.
4. **WHERE\:** Above `incremental_backup`\.
5. **WHEN\:** During script parsing.
6. **IF REMOVED\:** No functional impact.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

### Line 43

```bash
incremental_backup() {
```

1. **WHAT\:** Declares the incremental backup function.
2. **WHY\:** Provides a separate operation for creating oplog archives.
3. **HOW\:** The menu invokes it through `incr`\.
4. **WHERE\:** Script function definitions.
5. **WHEN\:** When executing `./mongo_backup.sh incr`\.
6. **IF REMOVED\:** The incremental menu option fails.
7. **INPUT / OUTPUT\:** Input: none. Output: oplog archive.
8. **DEPENDENCY\:** Bash.

### Line 44

```bash
TIMESTAMP=$(date +%Y%m%d%H%M)
```

1. **WHAT\:** Generates the archive timestamp.
2. **WHY\:** Makes archive filenames unique across different backup runs.
3. **HOW\:** `date` generates the current date and time.
4. **WHERE\:** Linux shell variable.
5. **WHEN\:** When incremental backup starts.
6. **IF REMOVED\:** Filename loses its timestamp.
7. **INPUT / OUTPUT\:** Input: system time. Output: timestamp.
8. **DEPENDENCY\:** Linux `date`\.

### Line 45

```bash
FILE="$OPLOG_DIR/oplog_backup_$TIMESTAMP.gz"
```

1. **WHAT\:** Constructs the oplog backup filename.
2. **WHY\:** Stores the archive in the correct directory.
3. **HOW\:** Combines the oplog directory and timestamp.
4. **WHERE\:** `/root/echoadd/oplog/`\.
5. **WHEN\:** Before starting the dump.
6. **IF REMOVED\:** The output path is unavailable to later commands.
7. **INPUT / OUTPUT\:** Input: directory and timestamp. Output: archive path.
8. **DEPENDENCY\:** `OPLOG_DIR`, `TIMESTAMP`\.

### Line 46

```bash
banner "STARTING INCREMENTAL BACKUP"
```

1. **WHAT\:** Displays the starting banner.
2. **WHY\:** Identifies the operation.
3. **HOW\:** Calls `banner`\.
4. **WHERE\:** Terminal.
5. **WHEN\:** At incremental backup start.
6. **IF REMOVED\:** No banner appears.
7. **INPUT / OUTPUT\:** Input: heading. Output: terminal message.
8. **DEPENDENCY\:** `banner`\.

### Line 47

```bash
track_user "INCREMENTAL BACKUP started"
```

1. **WHAT\:** Records the incremental backup start.
2. **WHY\:** Tracks who initiated the operation.
3. **HOW\:** Calls `track_user`\.
4. **WHERE\:** User activity log.
5. **WHEN\:** Before the dump command.
6. **IF REMOVED\:** The start event is not audited.
7. **INPUT / OUTPUT\:** Input: action description. Output: audit entry.
8. **DEPENDENCY\:** `track_user`\.

### Line 48

```bash
log "Starting incremental (oplog) backup..."
```

1. **WHAT\:** Writes the start message to the daily log.
2. **WHY\:** Provides operational visibility.
3. **HOW\:** Calls `log`\.
4. **WHERE\:** Terminal and daily log.
5. **WHEN\:** Before `mongodump`\.
6. **IF REMOVED\:** No start message appears in the log.
7. **INPUT / OUTPUT\:** Input: message. Output: log entry.
8. **DEPENDENCY\:** `log`\.

### Line 49

```bash
docker exec "$MONGO_CONTAINER" mongodump \
```

1. **WHAT\:** Starts `mongodump` inside the MongoDB container.
2. **WHY\:** Creates a MongoDB archive.
3. **HOW\:** Docker executes the MongoDB Database Tools command.
4. **WHERE\:** Container `mongodb1`\.
5. **WHEN\:** During incremental backup.
6. **IF REMOVED\:** No archive is generated.
7. **INPUT / OUTPUT\:** Input: container and command. Output: dump process.
8. **DEPENDENCY\:** Docker, `mongodump`\.

### Line 50

```bash
-u "$MONGO_USER" -p "$MONGO_PASS" \
```

1. **WHAT\:** Supplies authentication credentials.
2. **WHY\:** Allows access to protected MongoDB databases.
3. **HOW\:** Passes the username and password to `mongodump`\.
4. **WHERE\:** MongoDB connection arguments.
5. **WHEN\:** When connecting to MongoDB.
6. **IF REMOVED\:** Authentication may fail.
7. **INPUT / OUTPUT\:** Input: credentials. Output: authentication attempt.
8. **DEPENDENCY\:** MongoDB user account.

### Line 51

```bash
--authenticationDatabase "$AUTH_DB" \
```

1. **WHAT\:** Specifies the authentication database.
2. **WHY\:** Identifies where MongoDB should validate credentials.
3. **HOW\:** Passes `admin` to `mongodump`\.
4. **WHERE\:** MongoDB connection parameters.
5. **WHEN\:** Authentication.
6. **IF REMOVED\:** The wrong default authentication database may be selected.
7. **INPUT / OUTPUT\:** Input: `admin`\. Output: authentication database setting.
8. **DEPENDENCY\:** MongoDB authentication configuration.

### Line 52

```bash
--oplog \
```

1. **WHAT\:** Requests oplog capture as part of the dump.
2. **WHY\:** Captures database operations needed for a consistent replica-set backup.
3. **HOW\:** `mongodump` reads the replica-set oplog along with the database dump.
4. **WHERE\:** MongoDB database and replica-set oplog.
5. **WHEN\:** During the dump operation.
6. **IF REMOVED\:** Oplog information is not captured.
7. **INPUT / OUTPUT\:** Input: database state and oplog. Output: dump with oplog information.
8. **DEPENDENCY\:** Supported MongoDB replica-set configuration.

**Critical distinction\:** This command is not an oplog-only backup. Because it does not specify a narrower database or collection selection, it also dumps database data. Therefore, repeated `incr` runs can produce large, repeated dumps.

### Line 53

```bash
--archive="/data/oplog_backup.gz" \
```

1. **WHAT\:** Specifies the archive destination inside the container.
2. **WHY\:** Stores the dump and captured oplog information in one archive.
3. **HOW\:** Writes the archive to `/data/oplog_backup.gz`\.
4. **WHERE\:** Inside `mongodb1`\.
5. **WHEN\:** During `mongodump`\.
6. **IF REMOVED\:** The intended archive file is not created at this path.
7. **INPUT / OUTPUT\:** Input: archive path. Output: dump archive.
8. **DEPENDENCY\:** Writable `/data` directory.

### Line 54

```bash
--gzip
```

1. **WHAT\:** Compresses the archive.
2. **WHY\:** Reduces backup storage consumption.
3. **HOW\:** MongoDB Database Tools gzip-compress the archive data.
4. **WHERE\:** Inside the container during dump creation.
5. **WHEN\:** During incremental backup.
6. **IF REMOVED\:** The archive is not gzip-compressed.
7. **INPUT / OUTPUT\:** Input: dump data. Output: compressed archive.
8. **DEPENDENCY\:** `mongodump`\.

### Line 55

```bash
docker cp "$MONGO_CONTAINER":/data/oplog_backup.gz "$FILE"
```

1. **WHAT\:** Copies the archive from Docker to the host.
2. **WHY\:** Preserves the backup outside the container.
3. **HOW\:** Docker copies the archive to the path stored in `$FILE`\.
4. **WHERE\:** From container `/data` to host `/root/echoadd/oplog/`\.
5. **WHEN\:** After dump creation.
6. **IF REMOVED\:** The host will not receive the archive.
7. **INPUT / OUTPUT\:** Input: container archive. Output: host archive.
8. **DEPENDENCY\:** Docker, source file, destination permissions.

### Line 56

```bash
docker exec "$MONGO_CONTAINER" rm /data/oplog_backup.gz
```

1. **WHAT\:** Removes the temporary archive inside Docker.
2. **WHY\:** Prevents temporary archive accumulation.
3. **HOW\:** Executes `rm` inside the container.
4. **WHERE\:** Container `/data`\.
5. **WHEN\:** After the archive has been copied.
6. **IF REMOVED\:** Temporary files accumulate.
7. **INPUT / OUTPUT\:** Input: temporary archive path. Output: deleted file.
8. **DEPENDENCY\:** Docker and `rm`\.

### Line 57

```bash
log "Incremental backup completed: $FILE"
```

1. **WHAT\:** Records the archive completion message.
2. **WHY\:** Shows the backup destination.
3. **HOW\:** Calls `log`\.
4. **WHERE\:** Terminal and daily log.
5. **WHEN\:** After the copy operation.
6. **IF REMOVED\:** No completion message is logged.
7. **INPUT / OUTPUT\:** Input: archive path. Output: log entry.
8. **DEPENDENCY\:** `log`, `FILE`\.

### Line 58

```bash
banner "INCREMENTAL BACKUP COMPLETE"
```

1. **WHAT\:** Displays the completion banner.
2. **WHY\:** Makes the operation's final stage visible.
3. **HOW\:** Calls `banner`\.
4. **WHERE\:** Terminal.
5. **WHEN\:** At the end of incremental backup.
6. **IF REMOVED\:** No banner appears.
7. **INPUT / OUTPUT\:** Input: heading. Output: terminal message.
8. **DEPENDENCY\:** `banner`\.

### Line 59

```bash
track_user "INCREMENTAL BACKUP completed"
```

1. **WHAT\:** Records the incremental backup completion event.
2. **WHY\:** Provides an activity audit entry.
3. **HOW\:** Calls `track_user`\.
4. **WHERE\:** User activity log.
5. **WHEN\:** At the end of the function.
6. **IF REMOVED\:** Completion activity is not recorded.
7. **INPUT / OUTPUT\:** Input: activity. Output: audit record.
8. **DEPENDENCY\:** `track_user`\.

### Line 60

```bash
}
```

1. **WHAT\:** Closes the incremental backup function.
2. **WHY\:** Marks the end of its code block.
3. **HOW\:** Bash recognizes the closing brace.
4. **WHERE\:** After activity tracking.
5. **WHEN\:** During parsing and execution.
6. **IF REMOVED\:** The function definition becomes invalid.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

## 5\. Restore function

This is the most important section because it can overwrite existing database data.

### Line 61

```bash
# === RESTORE ===
```

1. **WHAT\:** Restore section comment.
2. **WHY\:** Identifies the recovery code.
3. **HOW\:** Bash ignores the comment.
4. **WHERE\:** Above `restore_to_point`\.
5. **WHEN\:** Script parsing.
6. **IF REMOVED\:** No functional impact.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

### Line 62

```bash
restore_to_point() {
```

1. **WHAT\:** Declares the restore function.
2. **WHY\:** Groups full backup restoration and oplog replay into one operation.
3. **HOW\:** The menu invokes it with the `restore` option.
4. **WHERE\:** Script function definitions.
5. **WHEN\:** When the operator executes the restore command.
6. **IF REMOVED\:** Restore functionality is unavailable.
7. **INPUT / OUTPUT\:** Input: backup paths. Output: restored MongoDB data.
8. **DEPENDENCY\:** Bash, Docker, `mongorestore`\.

### Line 63

```bash
FULL_BACKUP=$1
```

1. **WHAT\:** Captures the first function argument.
2. **WHY\:** Identifies which full backup should be restored.
3. **HOW\:** `$1` contains the first argument passed to the function.
4. **WHERE\:** Linux shell variable.
5. **WHEN\:** At the beginning of restore.
6. **IF REMOVED\:** The function loses its full backup path variable.
7. **INPUT / OUTPUT\:** Input: first argument. Output: `FULL_BACKUP`\.
8. **DEPENDENCY\:** Bash positional parameters.

### Line 64

```bash
OPLOG_BACKUP=$2
```

1. **WHAT\:** Captures the second function argument.
2. **WHY\:** Identifies the oplog archive to restore.
3. **HOW\:** `$2` contains the second argument.
4. **WHERE\:** Linux shell variable.
5. **WHEN\:** At restore startup.
6. **IF REMOVED\:** The oplog path is unavailable to subsequent commands.
7. **INPUT / OUTPUT\:** Input: second argument. Output: `OPLOG_BACKUP`\.
8. **DEPENDENCY\:** Bash positional parameters.

### Line 65

```bash
if [[ -z "$FULL_BACKUP" || -z "$OPLOG_BACKUP" ]]; then
```

1. **WHAT\:** Checks whether either backup path is empty.
2. **WHY\:** Prevents restoration without both required arguments.
3. **HOW\:** `-z` checks for an empty string; `||` means OR.
4. **WHERE\:** Restore validation.
5. **WHEN\:** Before starting restoration.
6. **IF REMOVED\:** Missing arguments will not be detected at this stage.
7. **INPUT / OUTPUT\:** Input: two path variables. Output: true or false condition.
8. **DEPENDENCY\:** Bash conditional syntax.

### Line 66

```bash
log "Usage: restore_to_point <full_backup.gz> <oplog_backup.gz>"
```

1. **WHAT\:** Displays the expected restore arguments in the log.
2. **WHY\:** Helps the operator correct an invalid command.
3. **HOW\:** Calls `log`\.
4. **WHERE\:** Terminal and daily log.
5. **WHEN\:** If either backup path is missing.
6. **IF REMOVED\:** The operator receives less helpful information.
7. **INPUT / OUTPUT\:** Input: usage text. Output: log entry.
8. **DEPENDENCY\:** `log`\.

### Line 67

```bash
exit 1
```

1. **WHAT\:** Terminates the script with a nonzero exit status.
2. **WHY\:** Signals that required restore arguments are missing.
3. **HOW\:** `exit 1` ends the current shell script.
4. **WHERE\:** Inside the validation condition.
5. **WHEN\:** When either argument is empty.
6. **IF REMOVED\:** The script continues with missing paths, potentially causing failures.
7. **INPUT / OUTPUT\:** Input: exit status `1`\. Output: unsuccessful termination.
8. **DEPENDENCY\:** Bash.

### Line 68

```bash
fi
```

1. **WHAT\:** Ends the `if` conditional.
2. **WHY\:** Completes the validation block.
3. **HOW\:** Bash recognizes the end of the conditional.
4. **WHERE\:** After `exit 1`\.
5. **WHEN\:** During script parsing.
6. **IF REMOVED\:** Syntax error.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

### Line 69

```bash
banner "STARTING POINT-IN-TIME RESTORE"
```

1. **WHAT\:** Displays the restore starting banner.
2. **WHY\:** Makes the recovery operation visible.
3. **HOW\:** Calls `banner`\.
4. **WHERE\:** Terminal.
5. **WHEN\:** After argument validation.
6. **IF REMOVED\:** No starting banner.
7. **INPUT / OUTPUT\:** Input: heading. Output: terminal message.
8. **DEPENDENCY\:** `banner`\.

### Line 70

```bash
track_user "RESTORE started using $FULL_BACKUP and $OPLOG_BACKUP"
```

1. **WHAT\:** Records which backup files were selected.
2. **WHY\:** Helps trace restore activity.
3. **HOW\:** Expands both backup path variables and calls `track_user`\.
4. **WHERE\:** User activity log.
5. **WHEN\:** Before restoring data.
6. **IF REMOVED\:** The selected archives are not recorded.
7. **INPUT / OUTPUT\:** Input: backup paths. Output: audit entry.
8. **DEPENDENCY\:** `track_user`, `FULL_BACKUP`, `OPLOG_BACKUP`\.

### Line 71

```bash
log "Restoring full backup: $FULL_BACKUP"
```

1. **WHAT\:** Logs the selected full backup.
2. **WHY\:** Identifies the archive being restored.
3. **HOW\:** Calls `log`\.
4. **WHERE\:** Daily log and terminal.
5. **WHEN\:** Before copying the full archive.
6. **IF REMOVED\:** No full backup selection message.
7. **INPUT / OUTPUT\:** Input: full backup path. Output: log entry.
8. **DEPENDENCY\:** `log`\.

### Line 72

```bash
docker cp "$FULL_BACKUP" "$MONGO_CONTAINER":/data/full_restore.gz
```

1. **WHAT\:** Copies the full backup from the host into the Docker container.
2. **WHY\:** Makes the archive available to `mongorestore`\.
3. **HOW\:** Docker copies the host archive to `/data/full_restore.gz`\.
4. **WHERE\:** From the host backup directory to the MongoDB container.
5. **WHEN\:** Before full database restoration.
6. **IF REMOVED\:** The restore tool will not find the archive at the expected path.
7. **INPUT / OUTPUT\:** Input: host archive. Output: container archive.
8. **DEPENDENCY\:** Docker, valid archive, container permissions.

### Line 73

```bash
docker exec "$MONGO_CONTAINER" mongorestore \
```

1. **WHAT\:** Starts the MongoDB restore command inside the container.
2. **WHY\:** Imports archived database data.
3. **HOW\:** Docker executes `mongorestore`\.
4. **WHERE\:** Container `mongodb1`\.
5. **WHEN\:** After copying the full backup.
6. **IF REMOVED\:** The full backup is never restored.
7. **INPUT / OUTPUT\:** Input: restore command. Output: MongoDB restoration process.
8. **DEPENDENCY\:** Docker, MongoDB Database Tools.

### Line 74

```bash
-u "$MONGO_USER" -p "$MONGO_PASS" \
```

1. **WHAT\:** Provides MongoDB authentication credentials.
2. **WHY\:** Allows the restore utility to connect to the protected database.
3. **HOW\:** Supplies username and password options.
4. **WHERE\:** Inside `mongorestore`\.
5. **WHEN\:** During restore authentication.
6. **IF REMOVED\:** Authentication may fail.
7. **INPUT / OUTPUT\:** Input: credentials. Output: authentication attempt.
8. **DEPENDENCY\:** MongoDB user and permissions.

### Line 75

```bash
--authenticationDatabase "$AUTH_DB" \
```

1. **WHAT\:** Specifies the authentication database.
2. **WHY\:** Ensures MongoDB authenticates against `admin`\.
3. **HOW\:** Passes the authentication database to `mongorestore`\.
4. **WHERE\:** MongoDB connection parameters.
5. **WHEN\:** During restoration.
6. **IF REMOVED\:** Authentication may use the wrong default database.
7. **INPUT / OUTPUT\:** Input: `admin`\. Output: authentication configuration.
8. **DEPENDENCY\:** MongoDB authentication settings.

### Line 76

```bash
--archive="/data/full_restore.gz" \
```

1. **WHAT\:** Specifies the archive to read.
2. **WHY\:** Tells `mongorestore` where the full backup exists.
3. **HOW\:** Reads the archive from the container filesystem.
4. **WHERE\:** `/data/full_restore.gz`\.
5. **WHEN\:** During full restoration.
6. **IF REMOVED\:** `mongorestore` will not read the intended archive.
7. **INPUT / OUTPUT\:** Input: archive path. Output: archived data read.
8. **DEPENDENCY\:** Existing archive file.

### Line 77

```bash
--gzip --drop
```

1. **WHAT\:** Enables decompression and drops existing collections before restoring matching collections.
2. **WHY\:** Reads the compressed archive and replaces matching collection contents rather than simply adding data to them.
3. **HOW\:** `--gzip` decompresses archived data. `--drop` drops collections that are being restored before recreating them.
4. **WHERE\:** MongoDB restore operation.
5. **WHEN\:** During full restoration.
6. **IF REMOVED\:** Without `--gzip`, the compressed archive cannot be read as intended. Without `--drop`, existing matching collections may remain and cause duplicate-key or conflicting-data problems.
7. **INPUT / OUTPUT\:** Input: compressed archive and existing collections. Output: restored collections.
8. **DEPENDENCY\:** `mongorestore`, MongoDB permissions.

(Data-loss warning)

`--drop` is destructive. It does not mean the entire MongoDB server is automatically erased, but matching collections can be dropped. Test recovery against an isolated MongoDB instance before production use.

### Line 78

```bash
docker exec "$MONGO_CONTAINER" rm /data/full_restore.gz
```

1. **WHAT\:** Deletes the temporary full restore archive.
2. **WHY\:** Avoids retaining unnecessary files in the container.
3. **HOW\:** Executes `rm` inside Docker.
4. **WHERE\:** Container `/data`\.
5. **WHEN\:** After full restoration.
6. **IF REMOVED\:** Temporary files accumulate.
7. **INPUT / OUTPUT\:** Input: temporary archive path. Output: deleted file.
8. **DEPENDENCY\:** Docker and `rm`\.

### Line 79

```bash
log "Replaying oplog backup: $OPLOG_BACKUP"
```

1. **WHAT\:** Logs the start of the oplog replay stage.
2. **WHY\:** Makes the recovery sequence visible.
3. **HOW\:** Calls `log` with the oplog archive path.
4. **WHERE\:** Terminal and daily log.
5. **WHEN\:** After full restore.
6. **IF REMOVED\:** No replay-start message.
7. **INPUT / OUTPUT\:** Input: oplog archive path. Output: log entry.
8. **DEPENDENCY\:** `log`, `OPLOG_BACKUP`\.

### Line 80

```bash
docker cp "$OPLOG_BACKUP" "$MONGO_CONTAINER":/data/oplog_restore.gz
```

1. **WHAT\:** Copies the oplog archive from the host to the container.
2. **WHY\:** Makes it available for replay.
3. **HOW\:** Docker copies the selected archive into `/data`\.
4. **WHERE\:** Host to container `mongodb1`\.
5. **WHEN\:** Before replay.
6. **IF REMOVED\:** The oplog archive will not be available at the expected location.
7. **INPUT / OUTPUT\:** Input: host oplog archive. Output: container archive.
8. **DEPENDENCY\:** Docker, valid source file.

### Line 81

```bash
docker exec "$MONGO_CONTAINER" mongorestore \
```

1. **WHAT\:** Starts another restore command.
2. **WHY\:** Executes the archive replay stage.
3. **HOW\:** Docker runs `mongorestore` inside the container.
4. **WHERE\:** `mongodb1`\.
5. **WHEN\:** After copying the oplog archive.
6. **IF REMOVED\:** No replay occurs.
7. **INPUT / OUTPUT\:** Input: restore command. Output: replay process.
8. **DEPENDENCY\:** Docker, `mongorestore`\.

### Line 82

```bash
-u "$MONGO_USER" -p "$MONGO_PASS" \
```

1. **WHAT\:** Supplies MongoDB credentials.
2. **WHY\:** Authenticates the replay operation.
3. **HOW\:** Passes the username and password.
4. **WHERE\:** Inside the restore command.
5. **WHEN\:** During replay authentication.
6. **IF REMOVED\:** Authentication may fail.
7. **INPUT / OUTPUT\:** Input: credentials. Output: authentication attempt.
8. **DEPENDENCY\:** MongoDB user and privileges.

### Line 83

```bash
--authenticationDatabase "$AUTH_DB" \
```

1. **WHAT\:** Sets the authentication database.
2. **WHY\:** Ensures the restore tool uses the correct authentication source.
3. **HOW\:** Passes `admin`\.
4. **WHERE\:** MongoDB connection parameters.
5. **WHEN\:** During replay.
6. **IF REMOVED\:** The default authentication database may be incorrect.
7. **INPUT / OUTPUT\:** Input: authentication database. Output: connection setting.
8. **DEPENDENCY\:** MongoDB authentication configuration.

### Line 84

```bash
--archive="/data/oplog_restore.gz" \
```

1. **WHAT\:** Specifies the archive containing the dump and oplog information.
2. **WHY\:** Identifies the archive to read.
3. **HOW\:** Opens the specified archive inside the container.
4. **WHERE\:** `/data/oplog_restore.gz`\.
5. **WHEN\:** During the second restore operation.
6. **IF REMOVED\:** The intended archive is not selected.
7. **INPUT / OUTPUT\:** Input: archive path. Output: archive contents.
8. **DEPENDENCY\:** Valid archive created with `mongodump --oplog`\.

### Line 85

```bash
--gzip --oplogReplay
```

1. **WHAT\:** Decompresses the archive and replays its oplog.
2. **WHY\:** Applies recorded operations to the restored database.
3. **HOW\:** `mongorestore` reads the archive's `oplog.bson` data and applies operations in sequence.
4. **WHERE\:** MongoDB database.
5. **WHEN\:** During the oplog replay stage.
6. **IF REMOVED\:** Without `--gzip`, the compressed archive cannot be processed as intended. Without `--oplogReplay`, recorded oplog operations are not replayed.
7. **INPUT / OUTPUT\:** Input: compressed dump and oplog. Output: database with replayed operations.
8. **DEPENDENCY\:** Compatible `mongorestore`, supported archive and MongoDB replica-set recovery conditions.

**Very important correction to your design\:**

Your second archive is not just an oplog file. The `incr` function also dumps database data. You are therefore restoring a second database dump, not simply applying changes since the previous full backup.

Also, the full backup itself already contains oplog information because it uses `--oplog`\. Your restore design needs to be redesigned around the actual archive format and desired recovery point.

### Line 86

```bash
docker exec "$MONGO_CONTAINER" rm /data/oplog_restore.gz
```

1. **WHAT\:** Removes the temporary oplog archive.
2. **WHY\:** Prevents unnecessary storage use inside the container.
3. **HOW\:** Runs `rm` inside Docker.
4. **WHERE\:** Container `/data`\.
5. **WHEN\:** After the replay command.
6. **IF REMOVED\:** Temporary archives accumulate.
7. **INPUT / OUTPUT\:** Input: temporary archive path. Output: deleted file.
8. **DEPENDENCY\:** Docker, `rm`\.

### Line 87

```bash
banner "POINT-IN-TIME RESTORE COMPLETE"
```

1. **WHAT\:** Displays the restore completion banner.
2. **WHY\:** Gives the operator a visible completion indication.
3. **HOW\:** Calls `banner`\.
4. **WHERE\:** Terminal.
5. **WHEN\:** After the replay stage.
6. **IF REMOVED\:** No completion banner appears.
7. **INPUT / OUTPUT\:** Input: heading. Output: terminal message.
8. **DEPENDENCY\:** `banner`\.

**Important\:** Your current code does not accept a recovery timestamp. Therefore, it does not implement arbitrary point-in-time recovery despite using the term `restore_to_point`\.

### Line 88

```bash
track_user "RESTORE completed"
```

1. **WHAT\:** Records the restore completion event.
2. **WHY\:** Creates an audit record.
3. **HOW\:** Calls `track_user`\.
4. **WHERE\:** User activity log.
5. **WHEN\:** At the end of the restore function.
6. **IF REMOVED\:** The completion event is not recorded.
7. **INPUT / OUTPUT\:** Input: activity description. Output: audit entry.
8. **DEPENDENCY\:** `track_user`\.

### Line 89

```bash
}
```

1. **WHAT\:** Closes the restore function.
2. **WHY\:** Marks the end of recovery logic.
3. **HOW\:** Bash recognizes the closing brace.
4. **WHERE\:** After completion tracking.
5. **WHEN\:** Script parsing.
6. **IF REMOVED\:** Function syntax becomes invalid.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

## 6\. Cleanup old backups

### Line 90

```bash
# === CLEANUP ===
```

1. **WHAT\:** Cleanup section comment.
2. **WHY\:** Separates backup retention logic.
3. **HOW\:** Bash ignores the comment.
4. **WHERE\:** Above cleanup function.
5. **WHEN\:** Script parsing.
6. **IF REMOVED\:** No functional impact.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

### Line 91

```bash
cleanup_old_backups() {
```

1. **WHAT\:** Declares the cleanup function.
2. **WHY\:** Automates removal of expired backup files.
3. **HOW\:** The menu calls this function using `cleanup`\.
4. **WHERE\:** Script function definitions.
5. **WHEN\:** When executing `./mongo_backup.sh cleanup`\.
6. **IF REMOVED\:** Cleanup functionality becomes unavailable.
7. **INPUT / OUTPUT\:** Input: none. Output: removed old files.
8. **DEPENDENCY\:** Bash, Linux `find`\.

### Line 92

```bash
banner "CLEANING OLD BACKUPS"
```

1. **WHAT\:** Displays the cleanup starting message.
2. **WHY\:** Informs the operator that old backups are being checked.
3. **HOW\:** Calls `banner`\.
4. **WHERE\:** Terminal.
5. **WHEN\:** At cleanup start.
6. **IF REMOVED\:** No starting banner.
7. **INPUT / OUTPUT\:** Input: heading. Output: terminal message.
8. **DEPENDENCY\:** `banner`\.

### Line 93

```bash
track_user "CLEANUP initiated"
```

1. **WHAT\:** Records the cleanup start.
2. **WHY\:** Tracks who initiated retention cleanup.
3. **HOW\:** Calls `track_user`\.
4. **WHERE\:** User activity log.
5. **WHEN\:** Before deleting files.
6. **IF REMOVED\:** Cleanup initiation is not audited.
7. **INPUT / OUTPUT\:** Input: activity. Output: audit entry.
8. **DEPENDENCY\:** `track_user`\.

### Line 94

```bash
log "Cleaning up files older than $DAYS_TO_KEEP days..."
```

1. **WHAT\:** Writes the cleanup retention message.
2. **WHY\:** Shows the configured retention period.
3. **HOW\:** Expands `$DAYS_TO_KEEP` and calls `log`\.
4. **WHERE\:** Terminal and daily log.
5. **WHEN\:** Before running `find`\.
6. **IF REMOVED\:** No retention message is logged.
7. **INPUT / OUTPUT\:** Input: retention value. Output: log entry.
8. **DEPENDENCY\:** `log`, `DAYS_TO_KEEP`\.

### Line 95

```bash
find "$FULL_DIR" "$OPLOG_DIR" -type f -mtime +$DAYS_TO_KEEP -exec rm -v {} \; | tee -a "$LOG_FILE"
```

1. **WHAT\:** Finds old backup files and deletes them.
2. **WHY\:** Controls backup storage consumption.
3. **HOW\:**
   
   - `find` searches both backup directories.
   - `-type f` selects files only.
   - `-mtime +14` selects files older than the specified age threshold.
   - `-exec rm -v {} \;` deletes each matching file and prints its name.
   - `tee -a` appends the output to the daily log.
4. **WHERE\:** `FULL_DIR` and `OPLOG_DIR`\.
5. **WHEN\:** When the cleanup operation runs.
6. **IF REMOVED\:** Old backups remain and storage consumption grows.
7. **INPUT / OUTPUT\:** Input: backup directories and retention period. Output: deleted file list.
8. **DEPENDENCY\:** Linux `find`, `rm`, `tee`, directory permissions.

**Production warning\:** This command deletes files permanently. It does not check whether a backup is the latest usable full backup or whether an oplog archive is still needed for recovery.

A safer production design should preserve all archives required for at least one complete recovery chain.

### Line 96

```bash
log "Cleanup complete."
```

1. **WHAT\:** Records the cleanup completion message.
2. **WHY\:** Provides a final log entry.
3. **HOW\:** Calls `log`\.
4. **WHERE\:** Terminal and daily log.
5. **WHEN\:** After the `find` command.
6. **IF REMOVED\:** The completion message disappears.
7. **INPUT / OUTPUT\:** Input: message. Output: log entry.
8. **DEPENDENCY\:** `log`\.

### Line 97

```bash
banner "CLEANUP COMPLETE"
```

1. **WHAT\:** Displays the cleanup completion banner.
2. **WHY\:** Makes the final stage visible.
3. **HOW\:** Calls `banner`\.
4. **WHERE\:** Terminal.
5. **WHEN\:** At the end of cleanup.
6. **IF REMOVED\:** No completion banner.
7. **INPUT / OUTPUT\:** Input: heading. Output: terminal message.
8. **DEPENDENCY\:** `banner`\.

### Line 98

```bash
track_user "CLEANUP completed"
```

1. **WHAT\:** Records cleanup completion.
2. **WHY\:** Provides an audit trail.
3. **HOW\:** Calls `track_user`\.
4. **WHERE\:** User activity log.
5. **WHEN\:** After cleanup.
6. **IF REMOVED\:** Completion is not audited.
7. **INPUT / OUTPUT\:** Input: activity description. Output: audit entry.
8. **DEPENDENCY\:** `track_user`\.

### Line 99

```bash
}
```

1. **WHAT\:** Closes the cleanup function.
2. **WHY\:** Completes its function definition.
3. **HOW\:** Bash recognizes the closing brace.
4. **WHERE\:** After the activity tracking.
5. **WHEN\:** Script parsing.
6. **IF REMOVED\:** Syntax error.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

## 7\. Menu and execution control

This section decides which function should execute based on the argument provided by the operator.

### Line 100

```bash
# === MENU ===
```

1. **WHAT\:** Menu section comment.
2. **WHY\:** Identifies the command-selection section.
3. **HOW\:** Bash ignores the comment.
4. **WHERE\:** Above the `case` statement.
5. **WHEN\:** Script parsing.
6. **IF REMOVED\:** No functional impact.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

### Line 101

```bash
case "$1" in
```

1. **WHAT\:** Starts a Bash case statement.
2. **WHY\:** Selects an operation based on the first command-line argument.
3. **HOW\:** Compares `$1` against the patterns below.
4. **WHERE\:** Script execution control.
5. **WHEN\:** Every time the script is executed.
6. **IF REMOVED\:** The menu selection logic becomes invalid.
7. **INPUT / OUTPUT\:** Input: first command-line argument. Output: matching branch.
8. **DEPENDENCY\:** Bash `case` syntax.

### Line 102

```bash
full)
```

1. **WHAT\:** Defines the `full` menu option.
2. **WHY\:** Allows the operator to request a full backup.
3. **HOW\:** Matches the first argument against `full`\.
4. **WHERE\:** Inside the `case` statement.
5. **WHEN\:** When executing `./mongo_backup.sh full`\.
6. **IF REMOVED\:** The full backup option is unavailable.
7. **INPUT / OUTPUT\:** Input: `full`\. Output: matching branch.
8. **DEPENDENCY\:** Bash `case`\.

### Line 103

```bash
full_backup
```

1. **WHAT\:** Calls the full backup function.
2. **WHY\:** Executes the full backup workflow.
3. **HOW\:** Bash executes the previously defined `full_backup` function.
4. **WHERE\:** Full backup menu branch.
5. **WHEN\:** When the operator supplies `full`\.
6. **IF REMOVED\:** Selecting `full` does not perform a backup.
7. **INPUT / OUTPUT\:** Input: no arguments. Output: full backup archive.
8. **DEPENDENCY\:** `full_backup`, Docker, MongoDB Database Tools.

### Line 104

```bash
;;
```

1. **WHAT\:** Terminates the current case branch.
2. **WHY\:** Prevents execution from continuing into another branch.
3. **HOW\:** Bash recognizes `;;` as the end of a case pattern.
4. **WHERE\:** After the full backup call.
5. **WHEN\:** After the selected operation.
6. **IF REMOVED\:** Case syntax or branch execution can become incorrect.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash `case` syntax.

### Line 105

```bash
incr)
```

1. **WHAT\:** Defines the incremental backup menu option.
2. **WHY\:** Allows the operator to request an oplog-containing dump.
3. **HOW\:** Matches `$1` against `incr`\.
4. **WHERE\:** Inside the case statement.
5. **WHEN\:** When executing `./mongo_backup.sh incr`\.
6. **IF REMOVED\:** The incremental backup option is unavailable.
7. **INPUT / OUTPUT\:** Input: `incr`\. Output: matching branch.
8. **DEPENDENCY\:** Bash `case`\.

### Line 106

```bash
incremental_backup
```

1. **WHAT\:** Calls the incremental backup function.
2. **WHY\:** Executes the oplog backup workflow.
3. **HOW\:** Invokes the function defined earlier.
4. **WHERE\:** Incremental menu branch.
5. **WHEN\:** When the first argument is `incr`\.
6. **IF REMOVED\:** No backup is performed for this option.
7. **INPUT / OUTPUT\:** Input: none. Output: archive containing database data and oplog.
8. **DEPENDENCY\:** `incremental_backup`, Docker, `mongodump`\.

### Line 107

```bash
;;
```

1. **WHAT\:** Ends the incremental backup branch.
2. **WHY\:** Separates it from the next branch.
3. **HOW\:** Terminates the case pattern.
4. **WHERE\:** After `incremental_backup`\.
5. **WHEN\:** After the incremental operation.
6. **IF REMOVED\:** Case structure may become incorrect.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

### Line 108

```bash
restore)
```

1. **WHAT\:** Defines the restore menu option.
2. **WHY\:** Allows operators to request database recovery.
3. **HOW\:** Matches `$1` against `restore`\.
4. **WHERE\:** Inside the case statement.
5. **WHEN\:** When executing `./mongo_backup.sh restore`\.
6. **IF REMOVED\:** Restore cannot be selected through the menu.
7. **INPUT / OUTPUT\:** Input: `restore`\. Output: matching branch.
8. **DEPENDENCY\:** Bash `case`\.

### Line 109

```bash
restore_to_point "$2" "$3"
```

1. **WHAT\:** Calls the restore function with two backup paths.
2. **WHY\:** Supplies the full backup and oplog archive to the recovery process.
3. **HOW\:** `$2` becomes `FULL_BACKUP`; `$3` becomes `OPLOG_BACKUP`\.
4. **WHERE\:** Restore menu branch.
5. **WHEN\:** When the operator executes a restore command.
6. **IF REMOVED\:** Selecting restore will not initiate recovery.
7. **INPUT / OUTPUT\:** Input: two archive paths. Output: restored MongoDB data.
8. **DEPENDENCY\:** `restore_to_point`, Docker, `mongorestore`\.

Example\:

```bash
./mongo_backup.sh restore \
/root/echoadd/full/full_backup_202612290900.gz \
/root/echoadd/oplog/oplog_backup_202612291000.gz
```

### Line 110

```bash
;;
```

1. **WHAT\:** Ends the restore menu branch.
2. **WHY\:** Separates restore from cleanup.
3. **HOW\:** Terminates the case pattern.
4. **WHERE\:** After `restore_to_point`\.
5. **WHEN\:** After the restore branch.
6. **IF REMOVED\:** Case syntax can become incorrect.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

### Line 111

```bash
cleanup)
```

1. **WHAT\:** Defines the cleanup menu option.
2. **WHY\:** Allows operators to remove expired backups.
3. **HOW\:** Matches `$1` against `cleanup`\.
4. **WHERE\:** Inside the case statement.
5. **WHEN\:** When executing `./mongo_backup.sh cleanup`\.
6. **IF REMOVED\:** Cleanup cannot be selected through the menu.
7. **INPUT / OUTPUT\:** Input: `cleanup`\. Output: matching branch.
8. **DEPENDENCY\:** Bash `case`\.

### Line 112

```bash
cleanup_old_backups
```

1. **WHAT\:** Calls the cleanup function.
2. **WHY\:** Executes the retention policy.
3. **HOW\:** Invokes the previously defined function.
4. **WHERE\:** Cleanup menu branch.
5. **WHEN\:** When the first argument is `cleanup`\.
6. **IF REMOVED\:** No files are cleaned up.
7. **INPUT / OUTPUT\:** Input: none. Output: expired backup files deleted.
8. **DEPENDENCY\:** `cleanup_old_backups`, `find`, `rm`\.

### Line 113

```bash
;;
```

1. **WHAT\:** Ends the cleanup branch.
2. **WHY\:** Separates cleanup from the default branch.
3. **HOW\:** Terminates the case pattern.
4. **WHERE\:** After the cleanup function call.
5. **WHEN\:** After cleanup execution.
6. **IF REMOVED\:** Case syntax may become incorrect.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

### Line 114

```bash
*)
```

1. **WHAT\:** Defines the default case pattern.
2. **WHY\:** Handles unsupported or missing commands.
3. **HOW\:** `*` matches any argument that did not match previous patterns.
4. **WHERE\:** Inside the case statement.
5. **WHEN\:** When the user provides an invalid option or no option.
6. **IF REMOVED\:** Invalid commands will not have a dedicated usage response.
7. **INPUT / OUTPUT\:** Input: unmatched argument. Output: default branch.
8. **DEPENDENCY\:** Bash `case`\.

### Line 115

```bash
echo -e "\nUsage: $0 {full|incr|restore <full.gz> <oplog.gz>|cleanup}\n"
```

1. **WHAT\:** Displays the available script commands.
2. **WHY\:** Helps operators understand how to use the script.
3. **HOW\:** `$0` expands to the script filename; `echo -e` prints the usage text.
4. **WHERE\:** Terminal.
5. **WHEN\:** When an unsupported command is supplied.
6. **IF REMOVED\:** No usage instructions appear.
7. **INPUT / OUTPUT\:** Input: script filename. Output: usage message.
8. **DEPENDENCY\:** Bash, `echo`\.

Example\:

```text
Usage: ./mongo_backup.sh {full|incr|restore <full.gz> <oplog.gz>|cleanup}
```

### Line 116

```bash
;;
```

1. **WHAT\:** Ends the default case branch.
2. **WHY\:** Completes the menu selection structure.
3. **HOW\:** Bash terminates the final case pattern.
4. **WHERE\:** At the end of the case statement.
5. **WHEN\:** During script execution.
6. **IF REMOVED\:** The case statement becomes incomplete.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

### Line 117

```bash
esac
```

1. **WHAT\:** Closes the entire case statement.
2. **WHY\:** Marks the end of command selection.
3. **HOW\:** Bash recognizes `esac` as the closing keyword for `case`\.
4. **WHERE\:** Final line of the script.
5. **WHEN\:** After executing the selected menu branch.
6. **IF REMOVED\:** Bash reports a syntax error.
7. **INPUT / OUTPUT\:** Input: menu selection. Output: completed menu execution.
8. **DEPENDENCY\:** Bash.

### Line 118

```bash
log "Cleaning up files older than $DAYS_TO_KEEP days..."
```

1. **WHAT\:** Logs the cleanup operation message.
2. **WHY\:** Shows the operator which retention period is being applied.
3. **HOW\:** Calls `log`, expands `$DAYS_TO_KEEP`, adds a timestamp and writes the message.
4. **WHERE\:** Terminal and `$LOG_FILE`\.
5. **WHEN\:** Before searching for old backup files.
6. **IF REMOVED\:** Cleanup still works, but the start message is not logged.
7. **INPUT / OUTPUT\:** Input: `DAYS_TO_KEEP=14`\. Output: timestamped log message.
8. **DEPENDENCY\:** `log()` function, `DAYS_TO_KEEP`, `LOG_FILE`\.

Example\:

```text
[2026-12-29 23:19:00] Cleaning up files older than 14 days...
```

### Line 119

```bash
find "$FULL_DIR" "$OPLOG_DIR" -type f -mtime +$DAYS_TO_KEEP -exec rm -v {} \; | tee -a "$LOG_FILE"
```

1. **WHAT\:** Finds and deletes old backup files from both directories.
2. **WHY\:** Prevents unlimited backup storage consumption.
3. **HOW (execution flow)\:**
   
   - `find`\: Searches the filesystem.
   - `"$FULL_DIR"`\: Searches full backup directory.
   - `"$OPLOG_DIR"`\: Searches oplog backup directory.
   - `-type f`\: Selects regular files only.
   - `-mtime +$DAYS_TO_KEEP`\: Selects files older than the configured age threshold.
   - `-exec`\: Executes a command on each matching file.
   - `rm -v`\: Deletes the file and prints its name.
   - `{}`\: Represents the current matching filename.
   - `\;`\: Marks the end of the `-exec` command.
   - `|`\: Sends command output to another command.
   - `tee -a`\: Displays and appends the output to the log.
4. **WHERE\:** Linux filesystem, inside `/root/echoadd/full` and `/root/echoadd/oplog`\.
5. **WHEN\:** When the operator runs the cleanup option.
6. **IF REMOVED\:** Old backup files will not be automatically deleted.
7. **INPUT / OUTPUT\:** Input: two directories and retention period. Output: deleted filenames.
8. **DEPENDENCY\:** `find`, `rm`, `tee`, `FULL_DIR`, `OPLOG_DIR`, `DAYS_TO_KEEP`, `LOG_FILE`\.

**Execution example\:**

Suppose your directory contains\:

```text
full/
├── full_backup_202612010900.gz
├── full_backup_202612150900.gz
└── full_backup_202612290900.gz

oplog/
├── oplog_backup_202612010900.gz
└── oplog_backup_202612290900.gz
```

If files meet the `-mtime +14` condition, they are deleted.

**Important\:** This command does not protect the latest full backup or its associated oplog archives. Production cleanup should preserve recoverable backup chains.

### Line 120

```bash
log "Cleanup complete."
```

1. **WHAT\:** Logs the cleanup completion message.
2. **WHY\:** Provides confirmation that the cleanup function reached this statement.
3. **HOW\:** Calls `log` and writes the message with a timestamp.
4. **WHERE\:** Terminal and daily log file.
5. **WHEN\:** After the `find` command.
6. **IF REMOVED\:** Cleanup still runs, but no completion message is logged.
7. **INPUT / OUTPUT\:** Input: completion message. Output: timestamped log.
8. **DEPENDENCY\:** `log()` function and `LOG_FILE`\.

### Line 121

```bash

```

1. **WHAT\:** Blank line.
2. **WHY\:** Separates cleanup logging from completion display.
3. **HOW\:** Bash performs no operation.
4. **WHERE\:** Between cleanup log statements and the banner.
5. **WHEN\:** During script parsing.
6. **IF REMOVED\:** No functional impact.
7. **INPUT / OUTPUT\:** No input or output.
8. **DEPENDENCY\:** None.

### Line 122

```bash
banner "CLEANUP COMPLETE"
```

1. **WHAT\:** Displays the cleanup completion banner.
2. **WHY\:** Makes the final cleanup status easy to identify.
3. **HOW\:** Calls `banner()` and passes `CLEANUP COMPLETE` as `$1`\.
4. **WHERE\:** Linux terminal.
5. **WHEN\:** After the cleanup completion log.
6. **IF REMOVED\:** Cleanup works, but the banner is not displayed.
7. **INPUT / OUTPUT\:** Input: banner heading. Output: formatted terminal message.
8. **DEPENDENCY\:** `banner()` function.

Example\:

```text
========== CLEANUP COMPLETE ==========
```

### Line 123

```bash
track_user "CLEANUP completed"
```

1. **WHAT\:** Records the cleanup completion activity.
2. **WHY\:** Maintains an audit trail of operations.
3. **HOW\:** Calls `track_user()`, which uses `whoami` and `date`\.
4. **WHERE\:** `/root/echoadd/logs/user_activity.log`\.
5. **WHEN\:** At the end of cleanup.
6. **IF REMOVED\:** Cleanup works, but the completion activity is not recorded.
7. **INPUT / OUTPUT\:** Input: activity description. Output: username, timestamp and action.
8. **DEPENDENCY\:** `track_user()`, `whoami`, `date`, `USER_LOG_FILE`\.

Example\:

```text
[2026-12-29 23:19:00] User: root | Action: CLEANUP completed
```

### Line 124

```bash
}
```

1. **WHAT\:** Closes the `cleanup_old_backups()` function.
2. **WHY\:** Marks the end of the cleanup function.
3. **HOW\:** Bash recognizes `}` as the closing function delimiter.
4. **WHERE\:** At the end of the cleanup section.
5. **WHEN\:** When Bash parses the script or finishes executing the function.
6. **IF REMOVED\:** The function definition becomes syntactically incomplete.
7. **INPUT / OUTPUT\:** No input or output.
8. **DEPENDENCY\:** Bash function syntax.

---

## Section 2: Menu and command execution

### Line 125

```bash

```

1. **WHAT\:** Blank line.
2. **WHY\:** Separates cleanup functionality from the menu section.
3. **HOW\:** Bash ignores it.
4. **WHERE\:** Between cleanup and menu.
5. **WHEN\:** During script parsing.
6. **IF REMOVED\:** No functional impact.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** None.

### Line 126

```bash
# === MENU ===
```

1. **WHAT\:** Menu section comment.
2. **WHY\:** Identifies the command-selection section.
3. **HOW\:** Bash ignores comments beginning with `#`\.
4. **WHERE\:** Above the `case` statement.
5. **WHEN\:** During script parsing.
6. **IF REMOVED\:** No functional impact.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash comment syntax.

### Line 127

```bash
case "$1" in
```

1. **WHAT\:** Starts a Bash `case` statement.
2. **WHY\:** Selects which backup operation to execute.
3. **HOW\:** Reads the first command-line argument `$1` and compares it with the available options.
4. **WHERE\:** Menu execution section.
5. **WHEN\:** Every time the script is executed.
6. **IF REMOVED\:** The menu selection structure cannot work.
7. **INPUT / OUTPUT\:** Input: first command-line argument. Output: matching operation.
8. **DEPENDENCY\:** Bash `case` syntax.

Example\:

```bash
./mongo_backup.sh full
```

Here\:

```text
$0 = ./mongo_backup.sh
$1 = full
$2 = empty
$3 = empty
```

### Line 128

```bash
full)
```

1. **WHAT\:** Defines the full backup menu option.
2. **WHY\:** Allows the operator to select a full backup.
3. **HOW\:** Matches `$1` against the string `full`\.
4. **WHERE\:** Inside the `case` statement.
5. **WHEN\:** When the operator enters `full`\.
6. **IF REMOVED\:** The full backup option will not be available.
7. **INPUT / OUTPUT\:** Input: `full`\. Output: matching case branch.
8. **DEPENDENCY\:** Bash `case`\.

### Line 129

```bash
full_backup
```

1. **WHAT\:** Calls the full backup function.
2. **WHY\:** Executes the full MongoDB backup operation.
3. **HOW\:** Bash invokes the previously defined `full_backup()` function.
4. **WHERE\:** Inside the `full` case branch.
5. **WHEN\:** When the user runs `./mongo_backup.sh full`\.
6. **IF REMOVED\:** Selecting `full` will not execute the backup.
7. **INPUT / OUTPUT\:** Input: no arguments. Output: full backup archive.
8. **DEPENDENCY\:** `full_backup()`, Docker, `mongodump`\.

### Line 130

```bash
;;
```

1. **WHAT\:** Ends the `full` case branch.
2. **WHY\:** Prevents the case statement from falling through into another branch.
3. **HOW\:** Bash recognizes `;;` as the end of the current pattern.
4. **WHERE\:** After `full_backup`\.
5. **WHEN\:** After the full backup branch executes.
6. **IF REMOVED\:** Case structure may become invalid or behave differently.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash `case` syntax.

### Line 131

```bash
incr)
```

1. **WHAT\:** Defines the incremental backup menu option.
2. **WHY\:** Allows the operator to select the oplog backup operation.
3. **HOW\:** Matches `$1` against `incr`\.
4. **WHERE\:** Inside the `case` statement.
5. **WHEN\:** When the user executes the script with `incr`\.
6. **IF REMOVED\:** The incremental backup option becomes unavailable.
7. **INPUT / OUTPUT\:** Input: `incr`\. Output: matching case branch.
8. **DEPENDENCY\:** Bash `case`\.

### Line 132

```bash
incremental_backup
```

1. **WHAT\:** Calls the incremental backup function.
2. **WHY\:** Executes the database dump with oplog capture.
3. **HOW\:** Bash invokes `incremental_backup()`\.
4. **WHERE\:** Inside the `incr` case branch.
5. **WHEN\:** When executing `./mongo_backup.sh incr`\.
6. **IF REMOVED\:** The `incr` option will not generate an archive.
7. **INPUT / OUTPUT\:** Input: no arguments. Output: compressed dump archive with oplog information.
8. **DEPENDENCY\:** `incremental_backup()`, Docker, `mongodump`\.

### Line 133

```bash
;;
```

1. **WHAT\:** Ends the incremental backup branch.
2. **WHY\:** Separates the incremental operation from restore.
3. **HOW\:** Terminates the current case pattern.
4. **WHERE\:** After `incremental_backup`\.
5. **WHEN\:** After the incremental branch.
6. **IF REMOVED\:** Case syntax may become incorrect.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

### Line 134

```bash
restore)
```

1. **WHAT\:** Defines the restore menu option.
2. **WHY\:** Allows operators to initiate database recovery.
3. **HOW\:** Matches `$1` against `restore`\.
4. **WHERE\:** Inside the `case` statement.
5. **WHEN\:** When executing `./mongo_backup.sh restore`\.
6. **IF REMOVED\:** Restore cannot be selected from the menu.
7. **INPUT / OUTPUT\:** Input: `restore`\. Output: matching branch.
8. **DEPENDENCY\:** Bash `case`\.

### Line 135

```bash
restore_to_point "$2" "$3"
```

1. **WHAT\:** Calls the restore function with two backup file paths.
2. **WHY\:** Provides the full backup and oplog archive required by the restore function.
3. **HOW\:** Passes the second and third script arguments into the function\:
   
   - `$2` becomes `FULL_BACKUP`\.
   - `$3` becomes `OPLOG_BACKUP`\.
4. **WHERE\:** Inside the restore case branch.
5. **WHEN\:** When the operator selects `restore`\.
6. **IF REMOVED\:** The restore function will not execute.
7. **INPUT / OUTPUT\:** Input: full backup path and oplog archive path. Output: restored database data.
8. **DEPENDENCY\:** `restore_to_point()`, Docker, `mongorestore`\.

Example\:

```bash
./mongo_backup.sh restore \
/root/echoadd/full/full_backup_202612290900.gz \
/root/echoadd/oplog/oplog_backup_202612291000.gz
```

Argument breakdown\:

| Variable | Value |
|--------|--------|
| `$0` | `./mongo_backup.sh` |
| `$1` | `restore` |
| `$2` | Full backup path |
| `$3` | Oplog backup path |

**Important\:** This function does not select a timestamp or guarantee point-in-time recovery. It passes two archive paths to the restore workflow.

### Line 136

```bash
;;
```

1. **WHAT\:** Ends the restore branch.
2. **WHY\:** Separates restore from cleanup.
3. **HOW\:** Terminates the current case pattern.
4. **WHERE\:** After `restore_to_point`\.
5. **WHEN\:** After the restore branch.
6. **IF REMOVED\:** Case structure may become invalid.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

### Line 137

```bash
cleanup)
```

1. **WHAT\:** Defines the cleanup menu option.
2. **WHY\:** Allows the operator to remove expired backup files.
3. **HOW\:** Matches `$1` against `cleanup`\.
4. **WHERE\:** Inside the `case` statement.
5. **WHEN\:** When running `./mongo_backup.sh cleanup`\.
6. **IF REMOVED\:** Cleanup cannot be selected from the menu.
7. **INPUT / OUTPUT\:** Input: `cleanup`\. Output: matching branch.
8. **DEPENDENCY\:** Bash `case`\.

### Line 138

```bash
cleanup_old_backups
```

1. **WHAT\:** Calls the cleanup function.
2. **WHY\:** Executes the backup retention policy.
3. **HOW\:** Bash invokes the previously defined `cleanup_old_backups()`\.
4. **WHERE\:** Inside the cleanup case branch.
5. **WHEN\:** When the operator selects `cleanup`\.
6. **IF REMOVED\:** The cleanup option will not delete old backups.
7. **INPUT / OUTPUT\:** Input: no arguments. Output: expired backup files removed.
8. **DEPENDENCY\:** `cleanup_old_backups()`, Linux `find`, `rm`\.

### Line 139

```bash
;;
```

1. **WHAT\:** Ends the cleanup branch.
2. **WHY\:** Separates cleanup from the default branch.
3. **HOW\:** Terminates the case pattern.
4. **WHERE\:** After `cleanup_old_backups`\.
5. **WHEN\:** After cleanup execution.
6. **IF REMOVED\:** Case structure may become invalid.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash.

### Line 140

```bash
*)
```

1. **WHAT\:** Defines the default menu branch.
2. **WHY\:** Handles invalid commands and missing arguments.
3. **HOW\:** `*` matches any first argument that did not match the previous options.
4. **WHERE\:** At the end of the `case` statement.
5. **WHEN\:** When the user provides an unsupported command or no command.
6. **IF REMOVED\:** No default handling for invalid commands.
7. **INPUT / OUTPUT\:** Input: unmatched command. Output: default branch.
8. **DEPENDENCY\:** Bash `case`\.

Example\:

```bash
./mongo_backup.sh test
```

Since `test` does not match `full`, `incr`, `restore` or `cleanup`, this branch executes.

### Line 141

```bash
echo -e "\nUsage: $0 {full|incr|restore <full.gz> <oplog.gz>|cleanup}\n"
```

1. **WHAT\:** Displays the script usage instructions.
2. **WHY\:** Helps the operator understand the available commands.
3. **HOW\:**
   
   - `echo`\: Prints text.
   - `-e`\: Enables escape-character interpretation.
   - `\n`\: Adds new lines.
   - `$0`\: Expands to the script filename.
   - `{full|incr|restore...|cleanup}`\: Shows supported operations.
4. **WHERE\:** Linux terminal.
5. **WHEN\:** When an invalid or missing command is supplied.
6. **IF REMOVED\:** The operator receives no usage instructions.
7. **INPUT / OUTPUT\:** Input: script filename. Output: usage instructions.
8. **DEPENDENCY\:** Bash, `echo`, `$0`\.

Example\:

```text
Usage: ./mongo_backup.sh {full|incr|restore <full.gz> <oplog.gz>|cleanup}
```

### Line 142

```bash
;;
```

1. **WHAT\:** Ends the default case branch.
2. **WHY\:** Completes the default menu operation.
3. **HOW\:** Bash recognizes `;;` as the case-pattern terminator.
4. **WHERE\:** After the usage message.
5. **WHEN\:** After displaying usage instructions.
6. **IF REMOVED\:** The case statement may become syntactically incomplete.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** Bash `case` syntax.

### Line 143

```bash
esac
```

1. **WHAT\:** Closes the entire `case` statement.
2. **WHY\:** Marks the end of menu execution control.
3. **HOW\:** `esac` is the closing keyword for `case`\.
4. **WHERE\:** At the end of the script's menu.
5. **WHEN\:** After one matching branch finishes.
6. **IF REMOVED\:** Bash reports an incomplete case statement.
7. **INPUT / OUTPUT\:** Input: selected menu option. Output: completed menu execution.
8. **DEPENDENCY\:** Bash.

### Line 144

```bash

```

1. **WHAT\:** Blank line.
2. **WHY\:** Provides visual separation.
3. **HOW\:** Bash ignores it.
4. **WHERE\:** After `esac`\.
5. **WHEN\:** During parsing.
6. **IF REMOVED\:** No functional impact.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** None.

### Line 145

```bash

```

1. **WHAT\:** Final blank line.
2. **WHY\:** Provides whitespace at the end of the script.
3. **HOW\:** Bash ignores it.
4. **WHERE\:** End of the file.
5. **WHEN\:** During script parsing.
6. **IF REMOVED\:** No functional impact.
7. **INPUT / OUTPUT\:** None.
8. **DEPENDENCY\:** None.

---

# 3\. Complete menu execution reference

Here is how all four commands connect to your functions.

**Command selection**

`case "$1" in`

**`full`**

`full_backup`

(Full dump)

**`incr`**

`incremental_backup`

(Oplog dump)

**`restore`**

`restore_to_point`

(Recovery)

**`cleanup`**

`cleanup_old_backups`

(File deletion)

## 4\. Commands you can execute

| Operation | Command |
|--------|--------|
| Full backup | `sudo ./mongo_backup.sh full` |
| Oplog backup | `sudo ./mongo_backup.sh incr` |
| Restore | `sudo ./mongo_backup.sh restore FULL_PATH OPLOG_PATH` |
| Cleanup | `sudo ./mongo_backup.sh cleanup` |
| Invalid option test | `sudo ./mongo_backup.sh test` |
| Syntax validation | `bash -n mongo_backup.sh` |

## 5\. Important things to remember

For an interview or production troubleshooting, understand these five points\:

1. `$0` represents the script filename.
2. `$1` represents the first argument.
3. `$2` represents the second argument.
4. `$3` represents the third argument.
5. `case` selects the function based on `$1`\.

**Final execution flow\:**

```text
Linux
  |
  v
Bash interpreter
  |
  v
Configuration
  |
  v
Create directories
  |
  v
Define functions
  |
  v
case "$1" in
  |
  +---- full ------> full_backup()
  |
  +---- incr ------> incremental_backup()
  |
  +---- restore ---> restore_to_point()
  |
  +---- cleanup --> cleanup_old_backups()
  |
  +---- invalid --> Display usage
  |
  v
esac
  |
  v
Script execution ends
```


