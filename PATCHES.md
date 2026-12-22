# Changes from upstream

This is the Asciiverse packaging of [Termcraft](https://github.com/pagel-s/termcraft)
by Sebastian Pagel: a 2D block-world survival game in the terminal (Rust
and crossterm), solo or co-op with up to eight players. Upstream is the
`upstream` remote; the `asciiverse` branch carries the changes below.

Built from upstream `main` at `14eaef8` (2026-10-26). The only commit after
the v0.2.0 tag changes upstream's WinGet workflow, so the game is 0.2.0
exactly.

## Licence

AGPL-3.0-only, as `Cargo.toml` and `LICENSE` state. `LICENSE` goes in
every archive.

## Code

- **Starts on Windows** (`src/renderer/terminal.rs`). The game asked the
  terminal for the keyboard enhancement flags (key releases) with
  crossterm's `PushKeyboardEnhancementFlags`, which crossterm always sends
  through the legacy Windows console API on Windows, and that refuses it
  ("not implemented for the legacy Windows API"), so the game stopped
  before drawing anything. On Windows the flags are no longer pushed (nor
  popped at exit); the Windows console reports key releases by itself.
  Everywhere else nothing changes.

## Packaging

- Upstream's workflows are removed: CI, docs, native archives, package
  feeds, crates.io, release and WinGet. They publish to crates.io, APT,
  Homebrew, WinGet and GitHub Pages under upstream's name and must not run
  from this fork.
- `.github/workflows/release.yml`: av archives `termcraft-<target>` for
  Linux (static, built in Alpine, x86-64 and ARM64), macOS (x86-64 and
  ARM64) and Windows (x86-64 and, since v0.2.0-av.3, ARM64 on a windows-11-arm
  runner, Rust 1.93.1; C runtime linked statically as upstream
  does), each with `termcraft`, `LICENSE`, `README.md`,
  `RELEASE_NOTES.md`, this file and the player guides upstream's own
  archives carry (`docs/`, `hosting/`), plus SHA256SUMS. Runs on our tags
  only (`*-av.*`). `asciiverse/package.sh` packs an archive.
- `asciiverse/termcraft.cast` is the 100x30 catalog preview: the start of
  Lantern Run on Easy, played by `asciiverse/record-preview.py`, which
  watches the screen and fights the guards with the sword.

## Checked

Linux: all 904 tests pass; static musl build played at 100x30 (classic
survival and Lantern Run); the inventory and crafting screen fit at 80x24
and 70x22; saves land in `$XDG_DATA_HOME/termcraft/saves`. Windows and
macOS: not built here.

## Ours

- **How to play it, at the top of README.md.** A short note on installing and
  starting it with av, or from a release archive; the original text follows
  unchanged.

- macOS archives in v0.2.0-av.3 are carried over unchanged from v0.2.0-av.2 (Mac
  runners oversubscribed; no Mac-side change). The workflow's macos-carry
  job downloads them; the real macos job is kept, switched off.
