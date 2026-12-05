"""Where the Vosk model folder comes from: the app folder, never the cwd.

Two resolvers live here: model_locator (test support: the model from any
checkout, so a git worktree borrows the main checkout's) and listener's own
`app_dir()`/`resolve_model_path()` (the app: a relative `model_path` from
settings.json belongs to the folder of the .exe when frozen, else of the source
files -- a shortcut or the login autostart entry gives the process another cwd).

`vosk-model-small-en-us-0.15/` is gitignored, so a `git worktree` of this repo
(the forge runner's fail-before tree) has no model folder of its own. The
resolver falls back to the MAIN checkout, which `git rev-parse --git-common-dir`
names from any linked worktree.

Real git, real temporary repos: nothing here is mocked, and the model folder is
always a dummy empty directory (the real 40 MB model is never copied).
"""

import os
import subprocess
import sys

import pytest

import listener
from listener import Listener, MODEL_PATH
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


# ---- listener: a relative model_path belongs to the APP folder, not the cwd ----

APP_DIR = os.path.dirname(os.path.abspath(listener.__file__))


def test_listener_model_path_is_the_app_folder_REG(tmp_path, monkeypatch):
    """REGRESSION: the model is found from another working directory.

    Launching the app from a shortcut or the autostart entry leaves the cwd
    elsewhere; before v1-02 the Listener kept the relative string and Vosk could
    not open the model folder from that cwd.
    """
    monkeypatch.chdir(tmp_path)

    assert Listener(model_path=MODEL_PATH).model_path == os.path.join(APP_DIR, MODEL_PATH)


def test_a_relative_model_path_from_source_is_the_repo_folder():
    """Run from the source tree, app_dir() is the folder of listener.py."""
    assert Listener(model_path=MODEL_PATH).model_path == os.path.join(APP_DIR, MODEL_PATH)


def test_a_frozen_app_resolves_against_the_exe_folder(tmp_path, monkeypatch):
    """PyInstaller sets sys.frozen and sys.executable: the model sits beside the .exe."""
    exe = tmp_path / "dist" / "VoiceCommands" / "VoiceCommands.exe"
    exe.parent.mkdir(parents=True)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe))

    expected = str(exe.parent / MODEL_PATH)
    assert Listener(model_path=MODEL_PATH).model_path == expected


def test_an_absolute_model_path_is_used_as_it_is(tmp_path):
    """settings.json may name another folder; an absolute path is never joined."""
    folder = tmp_path / "my-model"

    assert Listener(model_path=str(folder)).model_path == str(folder)
