#!/usr/bin/env python3
"""Interactive TUI course for mastering Eric's LazyVim Neovim setup."""

from __future__ import annotations

import curses
import json
import os
import shutil
import subprocess
import textwrap
from pathlib import Path

from lessons import LESSONS, Lesson

DATA_DIR = Path.home() / ".local" / "share" / "nvim-course"
PROGRESS_FILE = DATA_DIR / "progress.json"
SANDBOX_ROOT = DATA_DIR / "sandboxes"


def load_progress() -> set[str]:
    if not PROGRESS_FILE.exists():
        return set()
    try:
        data = json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
        return set(data.get("completed", []))
    except (json.JSONDecodeError, OSError):
        return set()


def save_progress(completed: set[str]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PROGRESS_FILE.write_text(
        json.dumps({"completed": sorted(completed)}, indent=2) + "\n",
        encoding="utf-8",
    )


def ensure_sandbox(lesson: Lesson, reset: bool = False) -> Path:
    sandbox = SANDBOX_ROOT / lesson.id
    if reset and sandbox.exists():
        shutil.rmtree(sandbox)
    if not sandbox.exists():
        sandbox.mkdir(parents=True, exist_ok=True)
        for rel, content in lesson.files.items():
            dest = sandbox / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(content, encoding="utf-8")
        if lesson.init_git:
            subprocess.run(["git", "init", "-q"], cwd=sandbox, check=False)
            subprocess.run(
                ["git", "config", "user.email", "course@local"], cwd=sandbox, check=False
            )
            subprocess.run(
                ["git", "config", "user.name", "Neovim Course"], cwd=sandbox, check=False
            )
            subprocess.run(["git", "add", "."], cwd=sandbox, check=False)
            subprocess.run(
                ["git", "commit", "-q", "-m", "Initial state"], cwd=sandbox, check=False
            )
            for rel, content in lesson.git_post_commit_files.items():
                dest = sandbox / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(content, encoding="utf-8")
    return sandbox


def build_detail_lines(lesson: Lesson, width: int, completed: bool, status_msg: str) -> list[tuple[str, int]]:
    """Return list of (line_text, color_pair_id) wrapped to width."""
    w = max(20, width - 2)
    lines: list[tuple[str, int]] = []

    badge = "[DONE]" if completed else "[TODO]"
    lines.append((f"{lesson.tier}  {badge}", 3 if completed else 2))
    lines.append((lesson.title, 1))
    lines.append(("-" * min(w, len(lesson.title) + 4), 4))

    for ln in textwrap.wrap(lesson.summary, width=w):
        lines.append((ln, 0))
    lines.append(("", 0))

    lines.append(("KEYMAPS FOR THIS LESSON", 2))
    for keys, desc in lesson.keymaps:
        prefix = f"  {keys:<24} "
        wrapped = textwrap.wrap(desc, width=max(12, w - len(prefix)))
        if wrapped:
            lines.append((prefix + wrapped[0], 5))
            for cont in wrapped[1:]:
                lines.append((" " * len(prefix) + cont, 0))
    lines.append(("", 0))

    lines.append(("CONCEPTS", 2))
    for item in lesson.concepts:
        wrapped = textwrap.wrap(item, width=w - 4)
        for idx, ln in enumerate(wrapped):
            bullet = "  * " if idx == 0 else "    "
            lines.append((bullet + ln, 0))
    lines.append(("", 0))

    lines.append(("HANDS-ON DRILL (press Enter or 'p' to launch nvim)", 3))
    for step in lesson.drill_prompt:
        for ln in textwrap.wrap(step, width=w - 2):
            lines.append(("  " + ln, 0))

    if status_msg:
        lines.append(("", 0))
        lines.append(("LAST CHECK RESULT", 2))
        for raw_ln in status_msg.splitlines():
            for ln in textwrap.wrap(raw_ln, width=w - 2) or [""]:
                color = 3 if status_msg.startswith("PASS") else 6
                lines.append(("  " + ln, color))

    return lines


def run_external(stdscr: curses.window, cmd: list[str], cwd: Path | None = None) -> int:
    curses.def_prog_mode()
    curses.endwin()
    try:
        res = subprocess.run(cmd, cwd=str(cwd) if cwd else None)
        return res.returncode
    finally:
        curses.reset_prog_mode()
        stdscr.clear()
        stdscr.refresh()


def draw_ui(
    stdscr: curses.window,
    selected: int,
    detail_scroll: int,
    completed: set[str],
    status_by_id: dict[str, str],
    banner: str,
) -> int:
    stdscr.erase()
    height, width = stdscr.getmaxyx()

    if height < 14 or width < 60:
        msg = "Terminal too small (need at least 60x14). Resize or press q to quit."
        stdscr.addnstr(0, 0, msg, width - 1)
        stdscr.refresh()
        return 0

    # Header
    done_cnt = len(completed)
    total_cnt = len(LESSONS)
    pct = int((done_cnt / total_cnt) * 100) if total_cnt else 0
    bar_w = 16
    filled = int((done_cnt / total_cnt) * bar_w) if total_cnt else 0
    bar = "#" * filled + "-" * (bar_w - filled)
    header = f" LazyVim TUI Course (Novice -> Expert)   [{bar}] {done_cnt}/{total_cnt} ({pct}%)"
    stdscr.attron(curses.color_pair(1) | curses.A_BOLD)
    stdscr.addnstr(0, 0, header.ljust(width), width - 1)
    stdscr.attroff(curses.color_pair(1) | curses.A_BOLD)

    body_top = 2
    body_h = height - 4
    left_w = max(28, min(40, width // 3))
    right_x = left_w + 2
    right_w = width - right_x - 1

    # Divider
    for y in range(body_top, body_top + body_h):
        stdscr.addch(y, left_w, curses.ACS_VLINE, curses.color_pair(4))

    # Left pane: syllabus list
    # Build display rows with tier headers
    rows: list[tuple[str, int | None]] = []
    last_tier = None
    sel_row = 0
    for idx, lesson in enumerate(LESSONS):
        if lesson.tier != last_tier:
            rows.append((lesson.tier, None))
            last_tier = lesson.tier
        if idx == selected:
            sel_row = len(rows)
        mark = "[x]" if lesson.id in completed else "[ ]"
        rows.append((f"{mark} {lesson.title}", idx))

    # Keep selected row in view
    list_scroll = 0
    if sel_row >= body_h:
        list_scroll = sel_row - body_h + 2
    visible_rows = rows[list_scroll : list_scroll + body_h]

    for i, (label, lesson_idx) in enumerate(visible_rows):
        y = body_top + i
        if lesson_idx is None:
            stdscr.attron(curses.color_pair(2) | curses.A_BOLD)
            stdscr.addnstr(y, 1, label, left_w - 2)
            stdscr.attroff(curses.color_pair(2) | curses.A_BOLD)
        else:
            is_sel = lesson_idx == selected
            is_done = LESSONS[lesson_idx].id in completed
            attr = curses.A_REVERSE | curses.A_BOLD if is_sel else (curses.color_pair(3) if is_done else 0)
            stdscr.attron(attr)
            stdscr.addnstr(y, 1, label.ljust(left_w - 2), left_w - 2)
            stdscr.attroff(attr)

    # Right pane: lesson details
    lesson = LESSONS[selected]
    detail_lines = build_detail_lines(
        lesson, right_w, lesson.id in completed, status_by_id.get(lesson.id, "")
    )
    max_scroll = max(0, len(detail_lines) - body_h)
    detail_scroll = max(0, min(detail_scroll, max_scroll))

    for i in range(body_h):
        line_idx = detail_scroll + i
        if line_idx >= len(detail_lines):
            break
        text, color_id = detail_lines[line_idx]
        attr = curses.color_pair(color_id)
        if color_id in (1, 2):
            attr |= curses.A_BOLD
        stdscr.addnstr(body_top + i, right_x, text, right_w, attr)

    # Footer / Controls
    footer_y = height - 2
    if banner:
        stdscr.addnstr(footer_y, 1, banner, width - 2, curses.color_pair(3) | curses.A_BOLD)
    controls = " j/k:Lesson  J/K:Scroll  Enter/p:Practice in nvim  v:Verify  r:Reset  m:Mark  t:Tutor  g:VimBeGood  q:Quit "
    stdscr.attron(curses.color_pair(1))
    stdscr.addnstr(height - 1, 0, controls.ljust(width), width - 1)
    stdscr.attroff(curses.color_pair(1))

    stdscr.refresh()
    return max_scroll


def main(stdscr: curses.window) -> None:
    curses.curs_set(0)
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_CYAN)   # Header/Footer
    curses.init_pair(2, curses.COLOR_YELLOW, -1)                 # Section titles
    curses.init_pair(3, curses.COLOR_GREEN, -1)                  # Success/Done
    curses.init_pair(4, curses.COLOR_BLUE, -1)                   # Borders
    curses.init_pair(5, curses.COLOR_CYAN, -1)                   # Keymaps
    curses.init_pair(6, curses.COLOR_RED, -1)                    # Error/Fail

    completed = load_progress()
    selected = 0
    # Start on first incomplete lesson
    for idx, lesson in enumerate(LESSONS):
        if lesson.id not in completed:
            selected = idx
            break

    detail_scroll = 0
    status_by_id: dict[str, str] = {}
    banner = ""

    while True:
        max_scroll = draw_ui(stdscr, selected, detail_scroll, completed, status_by_id, banner)
        banner = ""
        ch = stdscr.getch()

        if ch in (ord("q"), ord("Q")):
            break
        elif ch in (ord("j"), curses.KEY_DOWN):
            selected = min(len(LESSONS) - 1, selected + 1)
            detail_scroll = 0
        elif ch in (ord("k"), curses.KEY_UP):
            selected = max(0, selected - 1)
            detail_scroll = 0
        elif ch in (ord("J"), curses.KEY_NPAGE):
            detail_scroll = min(max_scroll, detail_scroll + 4)
        elif ch in (ord("K"), curses.KEY_PPAGE):
            detail_scroll = max(0, detail_scroll - 4)
        elif ch in (ord("p"), 10, 13, curses.KEY_ENTER):
            lesson = LESSONS[selected]
            sandbox = ensure_sandbox(lesson, reset=False)
            nvim_bin = shutil.which("nvim") or "/home/linuxbrew/.linuxbrew/bin/nvim"
            if not Path(nvim_bin).exists():
                status_by_id[lesson.id] = "FAIL: Could not find nvim in PATH."
                continue
            run_external(stdscr, [nvim_bin, lesson.open_file], cwd=sandbox)
            ok, msg = lesson.verify(sandbox)
            if ok:
                completed.add(lesson.id)
                save_progress(completed)
                status_by_id[lesson.id] = f"PASS: {msg}"
                banner = f"Completed: {lesson.title}!"
            else:
                status_by_id[lesson.id] = f"FAIL: {msg}"
                banner = "Drill not complete yet — see result below, press Enter to retry or 'r' to reset."
            detail_scroll = max_scroll
        elif ch == ord("v"):
            lesson = LESSONS[selected]
            sandbox = ensure_sandbox(lesson, reset=False)
            ok, msg = lesson.verify(sandbox)
            if ok:
                completed.add(lesson.id)
                save_progress(completed)
                status_by_id[lesson.id] = f"PASS: {msg}"
                banner = f"Verified: {lesson.title}!"
            else:
                status_by_id[lesson.id] = f"FAIL: {msg}"
                banner = "Not passing yet — check details."
            detail_scroll = max_scroll
        elif ch == ord("r"):
            lesson = LESSONS[selected]
            ensure_sandbox(lesson, reset=True)
            status_by_id.pop(lesson.id, None)
            banner = f"Reset sandbox for {lesson.title}."
        elif ch == ord("m"):
            lesson = LESSONS[selected]
            if lesson.id in completed:
                completed.remove(lesson.id)
                banner = f"Marked incomplete: {lesson.title}"
            else:
                completed.add(lesson.id)
                banner = f"Marked complete: {lesson.title}"
            save_progress(completed)
        elif ch == ord("t"):
            nvim_bin = shutil.which("nvim") or "/home/linuxbrew/.linuxbrew/bin/nvim"
            if Path(nvim_bin).exists():
                run_external(stdscr, [nvim_bin, "+Tutor"])
        elif ch == ord("g"):
            nvim_bin = shutil.which("nvim") or "/home/linuxbrew/.linuxbrew/bin/nvim"
            if Path(nvim_bin).exists():
                run_external(stdscr, [nvim_bin, "+VimBeGood"])


if __name__ == "__main__":
    os.environ.setdefault("ESCDELAY", "25")
    curses.wrapper(main)
