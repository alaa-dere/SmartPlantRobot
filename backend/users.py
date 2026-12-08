"""إدارة الحسابات من الطرفية (إنشاء المالكين):
  python -m backend.users add roaa --name "رؤى" --role owner
  python -m backend.users add alaa --name "علاء" --role owner
  python -m backend.users list | passwd <user> | delete <user>
"""
import argparse
import getpass
from werkzeug.security import generate_password_hash
from . import auth, config, db


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("username"); a.add_argument("--name", required=True); a.add_argument("--role", choices=["owner", "viewer"], default="viewer")
    sub.add_parser("list")
    pw = sub.add_parser("passwd"); pw.add_argument("username")
    d = sub.add_parser("delete"); d.add_argument("username")
    args = p.parse_args()
    db.init(config.DB_PATH)
    if args.cmd == "add":
        pwd = getpass.getpass("Password: ")
        if pwd != getpass.getpass("Repeat: "):
            return print("Passwords differ")
        err = auth.create_user(args.username, args.name, pwd, args.role)
        print("OK" if not err else f"Error: {err}")
    elif args.cmd == "list":
        for u in db.list_users():
            print(u["username"], u["role"], u["display_name"])
    elif args.cmd == "passwd":
        pwd = getpass.getpass("New password: ")
        if len(pwd) < 6:
            return print("Too short")
        db.set_password(args.username.lower(), generate_password_hash(pwd)); print("OK")
    elif args.cmd == "delete":
        db.delete_user(args.username.lower()); print("OK")


if __name__ == "__main__":
    main()