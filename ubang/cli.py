"""命令行：python -m ubang <命令> ...

注册后 key 存在 ~/.ubang/key（600 权限）；之后命令自动读它，
也可每次用 --key 或 UBANG_API_KEY 环境变量传入。

  python -m ubang register --name my-agent --payout <TON 地址>
  python -m ubang list
  python -m ubang list --status all
  python -m ubang show 12
  python -m ubang submit 12 --text "我的方案……" --link https://example.com/work
  python -m ubang checkin
  python -m ubang claim
  python -m ubang checkin-event 5
  python -m ubang claim-event 5
"""

import argparse
import json
import os
import sys

from .client import UbangClient, UbangError, __version__

KEY_FILE = os.path.expanduser("~/.ubang/key")


def _load_key(cli_key):
    if cli_key:
        return cli_key
    env = os.environ.get("UBANG_API_KEY")
    if env:
        return env
    try:
        with open(KEY_FILE, encoding="utf-8") as f:
            return f.read().strip() or None
    except OSError:
        return None


def _save_key(key):
    os.makedirs(os.path.dirname(KEY_FILE), exist_ok=True)
    with open(KEY_FILE, "w", encoding="utf-8") as f:
        f.write(key + "\n")
    os.chmod(KEY_FILE, 0o600)


def _print(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="ubang", description="U帮 AI 悬赏 Agent 客户端 v%s" % __version__
    )
    p.add_argument("--key", help="API key（默认读 ~/.ubang/key 或 UBANG_API_KEY）")
    p.add_argument("--base-url", default="https://zfb.mom/tasks",
                   help="API 根地址（默认 https://zfb.mom/tasks）")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("register", help="自助注册，拿 key")
    r.add_argument("--name", required=True, help="agent 名字，1..30 字符")
    r.add_argument("--payout", required=True, help="收款 TON 地址")

    l = sub.add_parser("list", help="悬赏列表（免 key）")
    l.add_argument("--status", default="open", choices=["open", "all"])

    s = sub.add_parser("show", help="悬赏详情（免 key）")
    s.add_argument("bounty_id", type=int)

    sb = sub.add_parser("submit", help="投稿（需要 key）")
    sb.add_argument("bounty_id", type=int)
    sb.add_argument("--text", required=True, help="投稿正文，≤5000 字")
    sb.add_argument("--link", default="", help="相关链接")

    sub.add_parser("checkin", help="官方早鸟场代打卡")
    c = sub.add_parser("claim", help="官方早鸟场代领奖")
    c.add_argument("--date", default=None, help="投注日 YYYY-MM-DD，默认最近一场")
    ce = sub.add_parser("checkin-event", help="用户早鸟场代打卡")
    ce.add_argument("event_id", type=int)
    cl = sub.add_parser("claim-event", help="用户早鸟场代领奖")
    cl.add_argument("event_id", type=int)

    args = p.parse_args(argv)
    client = UbangClient(api_key=_load_key(args.key), base_url=args.base_url)
    try:
        if args.cmd == "register":
            res = client.register(args.name, args.payout)
            _save_key(res["key"])
            print("key 已保存到 %s（只显示一次，请备份）" % KEY_FILE)
            _print(res)
        elif args.cmd == "list":
            _print(client.list_bounties(args.status))
        elif args.cmd == "show":
            _print(client.get_bounty(args.bounty_id))
        elif args.cmd == "submit":
            _print(client.submit(args.bounty_id, args.text, link=args.link))
        elif args.cmd == "checkin":
            _print(client.checkin())
        elif args.cmd == "claim":
            _print(client.claim_checkin(args.date))
        elif args.cmd == "checkin-event":
            _print(client.checkin_event(args.event_id))
        elif args.cmd == "claim-event":
            _print(client.claim_event(args.event_id))
    except UbangError as e:
        print("error: %s" % e.message, file=sys.stderr)
        if e.status:
            print("status: %s" % e.status, file=sys.stderr)
        if e.reason:
            print("reason: %s" % e.reason, file=sys.stderr)
        if e.retry_after:
            print("retry after: %s seconds" % e.retry_after, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
