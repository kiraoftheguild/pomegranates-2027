#!/usr/bin/env python3
"""Two pomegranates on a bench, drawn on the 2027 contribution graph, one day at a time.

usage: draw.py [--plan] [--today YYYY-MM-DD] [--no-push]
Each painted day gets COUNT[shade] commits dated that day, 12:00 UTC. A missed day is filled
on the next run, so running twice changes nothing. A day in the future is never drawn.
"""
import argparse, datetime as dt, os, subprocess, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
START = dt.date(2027, 1, 1)
END = dt.date(2027, 12, 31)
COUNT = {1: 1, 2: 4, 3: 7, 4: 10}  # the four shades as quarters of the busiest day
MARK = "cell "


def git(*args, **env):
    return subprocess.run(["git", "-C", str(HERE), *args], check=True, text=True,
                          stdout=subprocess.PIPE, env={**os.environ, **env}).stdout.strip()


def cells():
    rows = [l for l in (HERE / "picture.txt").read_text().splitlines() if l and l[0] != "#"]
    if len(rows) != 7 or {len(r) for r in rows} != {53}:
        sys.exit("picture.txt must be 7 rows of 53")
    sunday = START - dt.timedelta(days=START.isoweekday() % 7)  # columns run Sunday to Saturday
    out = {}
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c == ".":
                continue
            day = sunday + dt.timedelta(days=7 * x + y)
            if not START <= day <= END:
                sys.exit(f"cell {x},{y} falls outside 2027: {day}")
            out[day] = int(c)
    return dict(sorted(out.items()))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--plan", action="store_true")
    p.add_argument("--today", type=dt.date.fromisoformat)
    p.add_argument("--no-push", action="store_true")
    a = p.parse_args()
    if a.today and not a.no_push and not a.plan:
        sys.exit("--today is for trials: use it with --no-push or --plan")
    today = a.today or dt.datetime.now(dt.timezone.utc).date()
    plan = cells()
    if a.plan:
        for day, shade in plan.items():
            print(day, day.strftime("%a"), shade, COUNT[shade])
        print(f"{len(plan)} days, {sum(COUNT[s] for s in plan.values())} commits")
        return
    if git("branch", "--show-current") != "main":
        sys.exit("not on main")
    if not git("config", "--local", "--default", "", "user.email"):
        sys.exit("no account email set in this repository yet")
    done = Counter(s[len(MARK):] for s in git("log", "--format=%s").splitlines() if s.startswith(MARK))
    made = 0
    for day, shade in plan.items():
        if day > today:
            break
        when = f"{day}T12:00:00+0000"
        for _ in range(COUNT[shade] - done[str(day)]):
            git("commit", "-q", "--allow-empty", "-m", f"{MARK}{day}",
                GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
            made += 1
    if not a.no_push:
        git("push", "-q", "origin", "main")
        if git("ls-remote", "origin", "refs/heads/main").split("\t")[0] != git("rev-parse", "HEAD"):
            sys.exit("pushed, but GitHub's main is not our main")
    print(f"{made} new commits up to {today}")


if __name__ == "__main__":
    main()
