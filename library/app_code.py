#!/usr/bin/env python3
"""app-code: current, read-only copies of Neatlogs repos under ~/code, and their pull requests.

  app-code [REPO]                 fetch and check out origin/dev, the team's working branch
                                  (REPO: app = neatlogs-app, ai = neatlogs-ai; main is stale)
  app-code pr N [REPO]            check out pull request N in ~/code/<repo>-pr-N and print its title
  app-code branch NAME [REPO]     check out a branch in ~/code/<repo>-branch-<name>
  app-code bundle BRANCH OUT      a git bundle of an app branch, for the QAT VM

Reads over HTTPS with the bot's read-only GitHub token when gh is signed in, else over SSH with the
read-only deploy key. Push is disabled on every copy; never commit.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

REPOS = {"app": "neatlogs-app", "ai": "neatlogs-ai"}
DEFAULT = "dev"  # where the team works; staging and prod follow it
CODE = Path.home() / "code"


def run(*args, cwd=None):
    return subprocess.run(list(args), cwd=cwd, capture_output=True, text=True)


def last(r):
    return (r.stderr.strip().splitlines() or [""])[-1]


def ensure(name):
    """Clone once, keep push disabled, fetch. Returns the main checkout or None."""
    path = CODE / name
    https = run("gh", "auth", "status").returncode == 0
    url = f"https://github.com/neatlogs/{name}.git" if https else f"git@github.com:neatlogs/{name}.git"
    if not (path / ".git").exists():
        CODE.mkdir(parents=True, exist_ok=True)
        r = run("git", "clone", "--filter=blob:none", url, str(path), cwd=CODE)
        if r.returncode:
            print(f"Could not clone {name}: GitHub read access is not set up yet.", last(r))
            return None
    run("git", "remote", "set-url", "origin", url, cwd=path)
    run("git", "remote", "set-url", "--push", "origin", "no-push", cwd=path)  # read-only by construction
    r = run("git", "fetch", "--prune", "origin", cwd=path)
    if r.returncode:
        print("Fetch failed:", last(r))
        return None
    return path


def checkout(main, ref, folder):
    """A separate worktree per PR or branch, so main stays clean."""
    target = CODE / folder
    if target.exists():
        r = run("git", "checkout", "-q", "--detach", ref, cwd=target)
    else:
        r = run("git", "worktree", "add", "-q", "--detach", str(target), ref, cwd=main)
    if r.returncode:
        print("Checkout failed:", last(r))
        return None
    return target


def main(argv):
    repo = REPOS.get(argv[-1], None) if argv and argv[-1] in REPOS else None
    if repo:
        argv = argv[:-1]
    name = repo or REPOS["app"]
    path = ensure(name)
    if not path:
        return 2
    if argv[:1] == ["pr"] and len(argv) == 2 and argv[1].isdigit():
        n = argv[1]
        r = run("git", "fetch", "-q", "origin", f"+pull/{n}/head:refs/remotes/origin/pr/{n}", cwd=path)
        if r.returncode:
            print(f"No pull request {n} in {name}:", last(r))
            return 2
        target = checkout(path, f"origin/pr/{n}", f"{name}-pr-{n}")
        if not target:
            return 2
        info = run("gh", "pr", "view", n, "--repo", f"neatlogs/{name}", "--json",
                   "title,author,headRefName,baseRefName,state,url")
        meta = json.loads(info.stdout) if info.returncode == 0 else {}
        print(f"{target} = {name} PR #{n}: {meta.get('title', '')}".rstrip(": "))
        if meta:
            print(f"  {meta['headRefName']} -> {meta['baseRefName']} · {meta['state']} · "
                  f"{meta['author']['login']} · {meta['url']}")
        print(f"  Diff: git -C {target} diff origin/{meta.get('baseRefName', DEFAULT)}...HEAD")
        return 0
    if argv[:1] == ["branch"] and len(argv) == 2:
        safe = re.sub(r"[^A-Za-z0-9._-]+", "-", argv[1])
        target = checkout(path, f"origin/{argv[1]}", f"{name}-branch-{safe}")
        if not target:
            return 2
        print(f"{target} = {name} {argv[1]}", run("git", "log", "-1", "--format=%h %cs %s", cwd=target).stdout.strip())
        return 0
    if argv[:1] == ["bundle"] and len(argv) == 3:
        branch, out = argv[1], argv[2]
        r = run("git", "bundle", "create", str(Path(out).resolve()), f"origin/{branch}", cwd=path)
        print("Bundle written." if r.returncode == 0 else f"Bundle failed: {r.stderr.strip()[-200:]}")
        return r.returncode
    if argv:
        print(__doc__)
        return 2
    run("git", "checkout", "-q", "--detach", f"origin/{DEFAULT}", cwd=path)
    head = run("git", "log", "-1", "--format=%h %cs %s", f"origin/{DEFAULT}", cwd=path).stdout.strip()
    print(f"{path} at origin/{DEFAULT} {head}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
