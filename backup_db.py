"""Lab 44: back up and restore gym.db from the terminal (works even when the website will not start).

  python backup_db.py create              make a backup in the backups folder
  python backup_db.py list                show the backups
  python backup_db.py check FILE          check that a backup is healthy
  python backup_db.py restore FILE        restore a backup (stop python app.py first)
  python backup_db.py drill               run the 12-step recovery drill on a temporary copy
"""
import sys
from models import backup_model
from models.backup_model import BackupError

USAGE = __doc__


def main(argv):
    if len(argv) < 2 or argv[1] not in ("create", "list", "check", "restore", "drill"):
        print(USAGE)
        return 2
    command = argv[1]
    try:
        if command == "create":
            print("Backup saved:", backup_model.create_backup())
        elif command == "list":
            for b in backup_model.list_backups():
                counts = ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in b["counts"].items())
                print(f"{b['name']}  {'valid' if b['ok'] else 'DAMAGED'}  {b['size_kb']} KB  {counts}")
            if not backup_model.list_backups():
                print("No backups yet.")
        elif command in ("check", "restore"):
            if len(argv) < 3:
                print(f"Give the backup file name: python backup_db.py {command} FILE")
                return 2
            name = argv[2].replace("\\", "/").split("/")[-1]
            if command == "check":
                result = backup_model.check_database(backup_model.resolve(name))
                print("Valid." if result["ok"] else "NOT valid: " + " ".join(result["problems"]))
                return 0 if result["ok"] else 1
            if input(f"Restore {name} and replace ALL current data? Type RESTORE to continue: ").strip() != "RESTORE":
                print("Cancelled.")
                return 1
            result = backup_model.restore_backup(name)
            print(f"Restored {result['restored']}. The data it replaced was saved as {result['safety']}.")
        else:
            result = backup_model.run_drill()
            for s in result["steps"]:
                print(f"{s['n']:>2}. {'PASS' if s['ok'] else 'FAIL'}  {s['activity']}: {s['detail']}")
            print("Recovery drill passed." if result["ok"] else "Recovery drill FAILED.")
            return 0 if result["ok"] else 1
    except BackupError as e:
        print("Error:", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
