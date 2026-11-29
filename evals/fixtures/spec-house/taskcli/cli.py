import argparse

from taskcli.store import add_task, filter_tasks, load_tasks


def build_parser():
    p = argparse.ArgumentParser(prog="taskcli")
    p.add_argument("--file", default="tasks.json", help="task store")
    sub = p.add_subparsers(dest="cmd", required=True)
    add = sub.add_parser("add", help="add a task")
    add.add_argument("title")
    add.add_argument("--tag", action="append", default=[], dest="tags",
                     help="tag of the task; repeat for more")
    ls = sub.add_parser("list", help="list tasks")
    ls.add_argument("--tag", help="only tasks with this tag")
    return p


def format_task(task):
    return f"{task['id']}\t{task['title']}\t{','.join(task['tags'])}"


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.cmd == "add":
        print(format_task(add_task(args.file, args.title, args.tags)))
        return
    for task in filter_tasks(load_tasks(args.file), tag=args.tag):
        print(format_task(task))
