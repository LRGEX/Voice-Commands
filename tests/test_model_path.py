"""Tests for model_locator: the Vosk model must be found from any checkout.

`vosk-model-small-en-us-0.15/` is gitignored, so a `git worktree` of this repo
(the forge runner's fail-before tree) has no model folder of its own. The
resolver falls back to the MAIN checkout, which `git rev-parse --git-common-dir`
names from any linked worktree.

Real git, real temporary repos: nothing here is mocked, and the model folder is
always a dummy empty directory (the real 40 MB model is never copied).
"""

import subprocess

import pytest

from model_locator import model_path


def git(repo, *args):
    """Run git in `repo` and fail the test when it rejects the command."""
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True, check=True)


def make_repo(path):
    """An empty-but-committed repo: `git worktree add` needs a commit."""
    path.mkdir(parents=True)
    git(path, "init", "-q")
    (path / "README.md").write_text("test repo\n", encoding="utf-8")
    git(path, "add", "README.md")
    git(path, "commit", "-q", "-m", "init")
    return path.resolve()


def make_worktree(main, worktree):
    """A detached linked worktree of `main` (what fail-before runs in)."""
    git(main, "worktree", "add", "--detach", "-q", str(worktree), "HEAD")
    return worktree.resolve()


def test_model_path_ROOT_uses_this_checkout(tmp_path):
    repo = make_repo(tmp_path / "repo")
    model = repo / "vosk-model-small-en-us-0.15"
    model.mkdir()

    assert model_path("vosk-model-small-en-us-0.15", root=repo) == model


def test_model_path_ROOT_worktree_falls_back_to_main_checkout_REG(tmp_path):
    main = make_repo(tmp_path / "main")
    model = main / "vosk-model-small-en-us-0.15"
    model.mkdir()
    worktree = make_worktree(main, tmp_path / "wt")

    assert not (worktree / "vosk-model-small-en-us-0.15").exists()
    assert model_path("vosk-model-small-en-us-0.15", root=worktree) == model


def test_model_path_ROOT_missing_names_both_paths(tmp_path):
    main = make_repo(tmp_path / "main")
    worktree = make_worktree(main, tmp_path / "wt")
    local = worktree / "vosk-model-small-en-us-0.15"
    fallback = main / "vosk-model-small-en-us-0.15"

    with pytest.raises(FileNotFoundError) as failure:
        model_path("vosk-model-small-en-us-0.15", root=worktree)

    message = str(failure.value)
    assert str(local) in message
    assert str(fallback) in message
