# DiscordClipVoice retired lessons (grep on demand; never load whole)

## retired 2026-12-04 (lessons.md over 40 lines; not needed by v0-05/v0-06)
- L4 TTS fixtures: `SetOutputToWaveFile` writes a 46-byte header with an extra chunk before `data`. Put silence in the
  SSML (`<break time='1500ms'/>`) and read WAVs with the `wave` module, never by byte offset.
  `tests/fixtures/make_fixtures.ps1` re-creates the committed WAVs byte-for-byte. (v0-01)
- L5 Re-running an escalated item: `git diff dev escalated/<id>` lists newer `.forge/` files as deleted. Re-apply only the
  product paths, path by path; never merge or check out the escalated branch. (v0-01-r)
- L9 Python traps measured here: `tmp_path` is a Path (`os.fspath()` before string concat); a dataclass list field
  needs `field(default_factory=list)`. (v0-02)
- L11 `settings.load` rejects min_confidence > 1, so a low-confidence test builds `Command(...)` in code (threshold
  1.01, L1); the JSON validator stays the only gate for user files. (v0-03)
- L14 `git rev-parse --git-common-dir` prints the MAIN `.git` (absolute) from a linked worktree but `.git` (relative)
  in the main checkout; resolve it against the cwd. `model_locator.py` checks the local model folder FIRST. (v0-03b)
- L21 Undo a hand-applied mutation with a fresh edit, never `git checkout -- <file>` (it also drops the uncommitted fix).
