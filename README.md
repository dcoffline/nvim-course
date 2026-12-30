# nvim-course

An interactive terminal (TUI) course for mastering a modern **LazyVim** Neovim setup — progressing from Novice to Expert through 16 hands-on, auto-graded drills.

## Features

- **Zero dependencies** — uses Python 3's built-in `curses` module.
- **16 progressive lessons across 4 tiers:**
  - **Tier 1 (Novice):** Modes & relative line jumps, Vim grammar & `.` repeat, `which-key` & `snacks.nvim` file finder, search & scrolling.
  - **Tier 2 (Comfortable):** Text objects & `mini.ai`, `flash.nvim` navigation, buffers/splits & manual formatting (`conform.nvim`), comments/auto-pairs/TODOs.
  - **Tier 3 (Proficient):** LSP navigation & `blink.cmp`, diagnostics & `trouble.nvim`, Git hunks (`gitsigns.nvim`) & Lazygit, project grep & `grug-far.nvim`.
  - **Tier 4 (Expert):** Registers & clipboard, macros & visual block mode, quickfix (`:cdo`) & sessions (`persistence.nvim`), customizing LazyVim.
- **Live sandboxes & auto-verification:** Press `Enter` or `p` on any lesson to open `nvim` in an isolated sandbox (`~/.local/share/nvim-course/sandboxes/`); when you `:wq`, your solution is verified automatically and progress is saved to `~/.local/share/nvim-course/progress.json`.

## Quick Start

```sh
git clone https://github.com/dcoffline/nvim-course.git ~/src/nvim-course
chmod +x ~/src/nvim-course/app.py
ln -sf ~/src/nvim-course/app.py ~/.local/bin/nvim-course
nvim-course
```

Or run directly without symlinking:

```sh
python3 ~/src/nvim-course/app.py
```

## Controls

| Key | Action |
| --- | --- |
| `j` / `k` (or `↑` / `↓`) | Select lesson |
| `J` / `K` (or `PgDn` / `PgUp`) | Scroll lesson details |
| `Enter` / `p` | Launch `nvim` on the lesson's drill sandbox |
| `v` | Re-verify current sandbox |
| `r` | Reset current lesson's sandbox |
| `m` | Manually toggle lesson complete |
| `t` | Launch Neovim's built-in `:Tutor` |
| `g` | Launch `:VimBeGood` |
| `q` | Quit |
