#!/usr/bin/env python3
"""Remove tracked cache/ files from Git (keeps local files on disk).

Run once from the repository root on branch chore/remove-cache-csv:
    python3 remove_cache_from_git.py
Then commit and push as printed at the end. This script deletes itself.
"""
import os
import subprocess
import sys


def run(*args):
    return subprocess.run(args, capture_output=True, text=True)


def main():
    if not os.path.isdir(".git"):
        print("ERROR: run this from the repository root (no .git here).")
        return 1
    branch = run("git", "branch", "--show-current").stdout.strip()
    print(f"Branch: {branch}")
    if branch != "chore/remove-cache-csv":
        print("ERROR: expected branch chore/remove-cache-csv. Switch first:")
        print("  git checkout chore/remove-cache-csv")
        return 1
    tracked = run("git", "ls-files", "cache").stdout.splitlines()
    print(f"Tracked files under cache/: {len(tracked)}")
    if tracked:
        r = run("git", "rm", "-r", "--cached", "--quiet", "cache")
        if r.returncode != 0:
            print("ERROR: git rm failed:")
            print(r.stderr)
            return 1
    remaining = run("git", "ls-files", "cache").stdout.splitlines()
    print(f"Tracked files under cache/ after: {len(remaining)}")
    local = sum(len(files) for _, _, files in os.walk("cache")) if os.path.isdir("cache") else 0
    print(f"Local files kept on disk under cache/: {local}")
    os.remove(os.path.abspath(__file__))
    print("Helper removed itself. Now run exactly:")
    print("  git add -A -- .gitignore cache remove_cache_from_git.py")
    print("  git status --short | head -20")
    print('  git commit -m "chore: stop tracking cache/ CSVs (195 MB)"')
    print("  git push origin chore/remove-cache-csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
