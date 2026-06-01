param(
  [string]$NewDayHome = $(if ($env:NEWDAY_HOME) { $env:NEWDAY_HOME } else { ".\data\newday" }),
  [string]$BackupRoot = $(if ($env:NEWDAY_BACKUP_ROOT) { $env:NEWDAY_BACKUP_ROOT } else { ".\backups" })
)

$ErrorActionPreference = "Stop"
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$targetDir = Join-Path $BackupRoot $stamp
$archive = Join-Path $BackupRoot "newday-backup-$stamp.zip"
$dbPath = Join-Path $NewDayHome "database\newday.sqlite"
$objectsDir = Join-Path $NewDayHome "storage\objects"

New-Item -ItemType Directory -Force -Path $targetDir | Out-Null
New-Item -ItemType Directory -Force -Path $BackupRoot | Out-Null

if (Test-Path $dbPath) {
  $targetDbDir = Join-Path $targetDir "database"
  New-Item -ItemType Directory -Force -Path $targetDbDir | Out-Null
  Copy-Item -LiteralPath $dbPath -Destination (Join-Path $targetDbDir "newday.sqlite")
  foreach ($suffix in @("-wal", "-shm")) {
    $sidecar = "$dbPath$suffix"
    if (Test-Path $sidecar) {
      Copy-Item -LiteralPath $sidecar -Destination (Join-Path $targetDbDir "newday.sqlite$suffix")
    }
  }
}

if (Test-Path $objectsDir) {
  $targetStorageDir = Join-Path $targetDir "storage"
  New-Item -ItemType Directory -Force -Path $targetStorageDir | Out-Null
  Copy-Item -LiteralPath $objectsDir -Destination $targetStorageDir -Recurse
}

Compress-Archive -Path (Join-Path $targetDir "*") -DestinationPath $archive -Force
Remove-Item -LiteralPath $targetDir -Recurse -Force

Write-Host $archive

