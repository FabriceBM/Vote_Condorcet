"""Sync the LaTeX sources into a Git clone of the Overleaf project, as one commit. It never pushes.

Overleaf gives each project a Git repository (https://git.overleaf.com/<project id>; user name "git", an
Overleaf Git token as password). This script writes into a clone of it the same files as overleaf_zip.py
selects (the documents, their content, the generated tables and figures, OVERLEAF.md; only the note is called
main.tex), then commits them with a message naming the repository commit they come from. Pushing that commit
is a separate step: `git -C CLONE push`.

Edits made on Overleaf are not overwritten. The script finds the last commit it made in the clone
("Sync from GitHub <commit>"); if a file it writes was changed on Overleaf since then, it stops and lists
them: bring those edits into the repository first, which is the copy that counts. On the first sync there is
no such commit: files that differ from the repository are listed, and kept unless --overwrite is given.
Files of the Overleaf project that the repository does not have are listed, and removed only with --prune.

Run from the repository root:
    git clone https://git.overleaf.com/<project id> /path/to/clone
    python3 tools/overleaf_sync.py /path/to/clone [--overwrite] [--prune]
    git -C /path/to/clone push
"""
import fnmatch
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from overleaf_zip import INCLUDE, README, tracked                   # noqa: E402

MARK = "Sync from GitHub "


def git(clone, *args):
    return subprocess.run(["git", "-C", clone, *args], capture_output=True, text=True, check=True).stdout


def package():
    """{path in the project: bytes} for every file of the package."""
    files = sorted(f for f in tracked() if any(fnmatch.fnmatch(f, p) for p in INCLUDE)
                   and not f.endswith("/.gitkeep"))
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    out = {f: open(f, "rb").read() for f in files}
    out["OVERLEAF.md"] = README.replace("{commit}", commit).encode("utf8")
    return out, commit


def main(clone, overwrite=False, prune=False):
    if git(clone, "status", "--porcelain"):
        sys.exit(f"{clone} has uncommitted changes: commit or discard them first.")
    if subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True,
                      text=True).stdout:
        sys.exit("This repository has uncommitted changes: the package is built from its last commit's files.")
    files, commit = package()
    has_head = subprocess.run(["git", "-C", clone, "rev-parse", "--verify", "-q", "HEAD"],
                              capture_output=True).returncode == 0
    in_project = set(git(clone, "ls-files").split("\n")) - {""} if has_head else set()
    log = git(clone, "log", "--format=%H\t%s") if has_head else ""
    last = next((h for h, _, s in (line.partition("\t") for line in log.splitlines()) if s.startswith(MARK)), None)

    if last:
        edited = [f for f in git(clone, "diff", "--name-only", last, "HEAD").split("\n") if f in files]
        if edited:
            print(f"Changed on Overleaf since the last sync ({last[:7]}), and also written by this script:")
            print("\n".join(f"  {f}" for f in edited))
            sys.exit("Bring these edits into the repository first; nothing was written.")
    else:
        differ = [f for f in files if f in in_project
                  and open(os.path.join(clone, f), "rb").read() != files[f]]
        if differ and not overwrite:
            print("First sync: these files of the Overleaf project differ from the repository:")
            print("\n".join(f"  {f}" for f in differ))
            sys.exit("Check them, then rerun with --overwrite to replace them; nothing was written.")

    extra = sorted(in_project - set(files))
    for f, data in files.items():
        path = os.path.join(clone, f)
        os.makedirs(os.path.dirname(path) or clone, exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
    if prune:
        for f in extra:
            os.remove(os.path.join(clone, f))
    git(clone, "add", "-A")
    if not git(clone, "status", "--porcelain"):
        print(f"  The Overleaf clone already holds the files of commit {commit}: nothing to commit.")
        return
    git(clone, "commit", "-q", "-m", f"{MARK}{commit}",
        "-m", "Written by tools/overleaf_sync.py from the repository; edit the numbers there, not here.")
    print(git(clone, "show", "--stat", "--format=  commit %h: %s", "HEAD").rstrip())
    if extra and not prune:
        print("  In the Overleaf project only (kept; --prune removes them):")
        print("\n".join(f"    {f}" for f in extra))
    print(f"  Not pushed. To push: git -C {clone} push")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    main(args[0], overwrite="--overwrite" in sys.argv, prune="--prune" in sys.argv)
