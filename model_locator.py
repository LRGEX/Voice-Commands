"""Locate the Vosk model folder from any checkout of this repo (test support).

`vosk-model-small-en-us-0.15/` is gitignored, so a `git worktree` of this repo
(for example the forge runner's fail-before tree) has no model of its own. From
any linked worktree, `git rev-parse --git-common-dir` prints the MAIN checkout's
.git directory (see https://git-scm.com/docs/git-rev-parse#Documentation/git-rev-parse.txt---git-common-dir),
whose parent folder is the main repo root: the model can be loaded from there.

Only the tests import this module; listener.py and settings.py do not.
"""

import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
GIT_TIMEOUT_SEC = 15


def git_common_dir(root):
    """The main checkout's .git folder for `root`, or None when git cannot say."""
    try:
        done = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--git-common-dir"],
            capture_output=True, text=True, timeout=GIT_TIMEOUT_SEC)
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0 or not done.stdout.strip():
        return None
    common = Path(done.stdout.strip())
    # The main checkout prints the relative `.git`; a linked worktree already
    # prints the main checkout's absolute path.
    if not common.is_absolute():
        common = root / common
    return common.resolve()


def model_path(name, root=None):
    """The `name` folder inside `root`, else inside this repo's main checkout.

    `root` defaults to the folder holding this file (this checkout's repo root).
    Raises FileNotFoundError naming every path that was tried.
    """
    root = (Path(root) if root is not None else REPO_ROOT).resolve()
    local = root / name
    tried = [local]
    if local.is_dir():
        return local
    common = git_common_dir(root)
    if common is not None:
        fallback = common.parent / name
        if fallback != local:
            tried.append(fallback)
            if fallback.is_dir():
                return fallback
    raise FileNotFoundError(
        "Vosk model folder {!r} not found; tried {}".format(
            name, ", ".join(str(path) for path in tried)))
