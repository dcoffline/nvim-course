"""Curriculum and verifiable hands-on drills tailored to Eric's LazyVim config."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional


@dataclass
class Lesson:
    id: str
    tier: str
    title: str
    summary: str
    keymaps: list[tuple[str, str]]
    concepts: list[str]
    drill_prompt: list[str]
    files: dict[str, str]
    open_file: str
    verify: Callable[[Path], tuple[bool, str]]
    init_git: bool = False
    git_post_commit_files: dict[str, str] = field(default_factory=dict)


def _norm(text: str) -> str:
    return "\n".join(line.rstrip() for line in text.strip().splitlines())


def _check_exact(rel_path: str, expected: str) -> Callable[[Path], tuple[bool, str]]:
    def _verify(sandbox: Path) -> tuple[bool, str]:
        target = sandbox / rel_path
        if not target.exists():
            return False, f"File missing: {rel_path}"
        actual = _norm(target.read_text(encoding="utf-8"))
        exp = _norm(expected)
        if actual == exp:
            return True, "Exact match! Clean edit."
        actual_lines = actual.splitlines()
        exp_lines = exp.splitlines()
        for idx, (a, e) in enumerate(zip(actual_lines, exp_lines), start=1):
            if a != e:
                return False, f"Line {idx} differs:\n  got:      {a!r}\n  expected: {e!r}"
        return (
            False,
            f"Line count differs (got {len(actual_lines)}, expected {len(exp_lines)}).",
        )

    return _verify


def _check_contains(
    rel_path: str, required: list[str], forbidden: Optional[list[str]] = None
) -> Callable[[Path], tuple[bool, str]]:
    def _verify(sandbox: Path) -> tuple[bool, str]:
        target = sandbox / rel_path
        if not target.exists():
            return False, f"File missing: {rel_path}"
        content = target.read_text(encoding="utf-8")
        for req in required:
            if req not in content:
                return False, f"Missing expected text in {rel_path}: {req!r}"
        for bad in forbidden or []:
            if bad in content:
                return False, f"Still found unwanted text in {rel_path}: {bad!r}"
        return True, "All checks passed!"

    return _verify


def _verify_python_runs(rel_path: str, expected_stdout: str) -> Callable[[Path], tuple[bool, str]]:
    def _verify(sandbox: Path) -> tuple[bool, str]:
        target = sandbox / rel_path
        if not target.exists():
            return False, f"File missing: {rel_path}"
        res = subprocess.run(
            ["python3", str(target)],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if res.returncode != 0:
            err = (res.stderr or res.stdout).strip().splitlines()[-1:] or ["unknown error"]
            return False, f"Script failed: {err[0]}"
        out = res.stdout.strip()
        if out != expected_stdout.strip():
            return False, f"Output mismatch: got {out!r}, expected {expected_stdout.strip()!r}"
        return True, f"Script ran cleanly and printed {out!r}!"

    return _verify


def _verify_git_hunk(sandbox: Path) -> tuple[bool, str]:
    target = sandbox / "config.py"
    if not target.exists():
        return False, "config.py is missing."
    content = target.read_text(encoding="utf-8")
    if "DEBUG = True" in content:
        return False, "DEBUG is still True — reset that hunk with <leader>ghr!"
    if "TIMEOUT = 30" not in content:
        return False, "TIMEOUT = 30 should be kept!"
    return True, "Bad hunk reverted and good change preserved!"


def _verify_multi_file_replace(
    files: list[str], old: str, new: str
) -> Callable[[Path], tuple[bool, str]]:
    def _verify(sandbox: Path) -> tuple[bool, str]:
        for rel in files:
            p = sandbox / rel
            if not p.exists():
                return False, f"Missing file: {rel}"
            txt = p.read_text(encoding="utf-8")
            if old in txt:
                return False, f"{rel} still contains {old!r}"
            if new not in txt:
                return False, f"{rel} is missing {new!r}"
        return True, f"Updated all {len(files)} files cleanly!"

    return _verify


def _verify_json_lines(rel_path: str, expected_items: list[dict]) -> Callable[[Path], tuple[bool, str]]:
    def _verify(sandbox: Path) -> tuple[bool, str]:
        target = sandbox / rel_path
        if not target.exists():
            return False, f"File missing: {rel_path}"
        lines = [ln.strip() for ln in target.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if len(lines) != len(expected_items):
            return False, f"Expected {len(expected_items)} JSON lines, got {len(lines)}."
        for idx, (ln, exp) in enumerate(zip(lines, expected_items), start=1):
            try:
                parsed = json.loads(ln)
            except json.JSONDecodeError as e:
                return False, f"Line {idx} is not valid JSON: {e}"
            if parsed != exp:
                return False, f"Line {idx} mismatch: got {parsed}, expected {exp}"
        return True, f"All {len(expected_items)} lines converted to valid JSON!"

    return _verify


LESSONS: list[Lesson] = [
    # -------------------------------------------------------------------------
    # TIER 1: NOVICE
    # -------------------------------------------------------------------------
    Lesson(
        id="01_modes_and_motions",
        tier="Tier 1: Novice",
        title="1. Modes, Motions & Relative Numbers",
        summary="Master Normal vs Insert mode, word motions, and counted jumps with your relativenumber=true setting.",
        keymaps=[
            ("h / j / k / l", "Move left / down / up / right"),
            ("<N>j / <N>k", "Jump N lines down/up (read the relative number!)"),
            ("w / b / e", "Next word / previous word / end of word"),
            ("0 / ^ / $", "Start of line / first non-blank / end of line"),
            ("i / a / o / O", "Insert before / append after / open line below / above"),
            ("x / dd / u", "Delete char / delete line / undo"),
            (":wq", "Save and quit back to this course"),
        ],
        concepts=[
            "Your options.lua enables relativenumber=true. Instead of tapping jjjjj, glance at the left gutter and type 5j.",
            "Stay in Normal mode by default; dip into Insert mode only for the exact edit, then press Esc.",
            "Avoid arrow keys — your hands stay on home row for every motion and chord.",
        ],
        drill_prompt=[
            "Open drill.txt and:",
            "  1. Delete every line that says 'DELETE ME' (use <N>j + dd).",
            "  2. Fix the typo 'Neovmi' -> 'Neovim' (use w + x or cw).",
            "  3. Save & quit (:wq) to auto-verify.",
        ],
        files={
            "drill.txt": (
                "# Drill 1: Modes & Relative Line Jumps\n"
                "Welcome to Neovmi!\n"
                "DELETE ME\n"
                "Relative line numbers make vertical jumps effortless.\n"
                "Count the gutter number and press <N>j.\n"
                "DELETE ME\n"
                "Use w, b, and e to hop across words.\n"
                "DELETE ME\n"
                "Save and quit with :wq when done.\n"
            ),
        },
        open_file="drill.txt",
        verify=_check_exact(
            "drill.txt",
            (
                "# Drill 1: Modes & Relative Line Jumps\n"
                "Welcome to Neovim!\n"
                "Relative line numbers make vertical jumps effortless.\n"
                "Count the gutter number and press <N>j.\n"
                "Use w, b, and e to hop across words.\n"
                "Save and quit with :wq when done.\n"
            ),
        ),
    ),
    Lesson(
        id="02_operators_and_dot",
        tier="Tier 1: Novice",
        title="2. Vim Grammar & Dot Repeat",
        summary="Combine operators (d, c, y) with motions and replay edits effortlessly with '.' (dot).",
        keymaps=[
            ("dw / cw", "Delete word / change word (deletes and enters Insert)"),
            ("d$ or D", "Delete to end of line"),
            ("c$ or C", "Change to end of line"),
            ("yy / p / P", "Yank line / paste after / paste before"),
            (".", "Repeat the last change!"),
            ("u / <C-r>", "Undo / Redo"),
        ],
        concepts=[
            "Vim commands follow a verb + noun grammar: operator + motion (e.g. d + w = delete word, c + $ = change to end of line).",
            "The dot command (.) repeats your entire last edit — including what you typed in Insert mode.",
            "Pair a search (/foo) with cw + Esc, then press n . n . n . to surgically update matches.",
        ],
        drill_prompt=[
            "Open config.env and:",
            "  1. Change every 'staging' value to 'production' (try /staging then cw production Esc, then n .).",
            "  2. Remove the trailing '# remove me' comment on line 4 using D.",
            "  3. Save & quit (:wq).",
        ],
        files={
            "config.env": (
                "APP_ENV=staging\n"
                "API_ENV=staging\n"
                "WORKER_ENV=staging\n"
                "LOG_LEVEL=info # remove me\n"
                "CACHE_ENV=staging\n"
            ),
        },
        open_file="config.env",
        verify=_check_exact(
            "config.env",
            (
                "APP_ENV=production\n"
                "API_ENV=production\n"
                "WORKER_ENV=production\n"
                "LOG_LEVEL=info\n"
                "CACHE_ENV=production\n"
            ),
        ),
    ),
    Lesson(
        id="03_which_key_and_snacks",
        tier="Tier 1: Novice",
        title="3. Which-Key & Snacks File Finder",
        summary="Navigate projects using LazyVim's Space leader, which-key popups, and snacks.nvim picker/explorer.",
        keymaps=[
            ("<Space> (pause)", "Open which-key popup showing all leader groups"),
            ("<leader><space>", "Find files in project (snacks picker)"),
            ("<leader>e", "Toggle Snacks file explorer"),
            ("<leader>sk", "Fuzzy-search every keymap in your config"),
            ("<leader>fr", "Recent files"),
            ("q / <Esc>", "Close picker or explorer"),
        ],
        concepts=[
            "In LazyVim, <leader> is Space. You never have to memorize everything at once — press Space and read which-key.",
            "<leader>sk is your superpower: fuzzy-search any feature (e.g. 'format', 'git', 'buffer') to see its exact binding.",
            "Press <leader><space> to jump to any file in a project without touching a folder tree.",
        ],
        drill_prompt=[
            "You'll start in answer.txt inside a nested project folder.",
            "  1. Press <leader><space> (or <leader>e) to find 'secret_code.txt'.",
            "  2. Read the code inside it, return to answer.txt (<leader>bb or <leader><space>).",
            "  3. Replace PENDING with the exact secret code, then :wqa.",
        ],
        files={
            "answer.txt": "SECRET_CODE=PENDING\n",
            "services/auth/internal/secret_code.txt": "LAZYVIM-SNACKS-42\n",
            "services/billing/README.md": "Nothing here — keep looking!\n",
            "services/web/index.html": "<h1>Hello</h1>\n",
        },
        open_file="answer.txt",
        verify=_check_exact("answer.txt", "SECRET_CODE=LAZYVIM-SNACKS-42\n"),
    ),
    Lesson(
        id="04_search_and_scrolling",
        tier="Tier 1: Novice",
        title="4. Search, Jumps & Scrolling",
        summary="Move through large files fast with /, *, gg/G, <C-d>/<C-u>, and jump list (<C-o>/<C-i>).",
        keymaps=[
            ("/pattern / ?pattern", "Search forward / backward"),
            ("n / N", "Next / previous search match"),
            ("* / #", "Search forward / backward for word under cursor"),
            ("<Esc>", "Clear search highlight (LazyVim default)"),
            ("gg / G / <N>G", "Top / bottom / line N"),
            ("<C-d> / <C-u> / zz", "Half-page down / up / center screen"),
            ("<C-o> / <C-i>", "Jump back / jump forward in jump list"),
        ],
        concepts=[
            "Your options.lua sets scrolloff=4 and disables smooth scrolling, making <C-d>/<C-u> instant and crisp.",
            "Put your cursor on any identifier and press * to jump through every occurrence.",
            "After jumping far away (with / or G), press <C-o> to teleport right back to where you were.",
        ],
        drill_prompt=[
            "Open server.log (a long file) and:",
            "  1. Search for /CRITICAL (press Enter) and change 'status=FAIL' on that line to 'status=FIXED'.",
            "  2. Jump to the bottom with G and change 'EOF_CHECK=false' to 'EOF_CHECK=true'.",
            "  3. Save & quit (:wq).",
        ],
        files={
            "server.log": (
                "\n".join(f"2026-12-30 08:{i:02d}:00 INFO heartbeat ok" for i in range(1, 30))
                + "\n2026-12-30 08:30:00 CRITICAL worker_01 status=FAIL\n"
                + "\n".join(f"2026-12-30 08:{i:02d}:00 INFO heartbeat ok" for i in range(31, 60))
                + "\nEOF_CHECK=false\n"
            ),
        },
        open_file="server.log",
        verify=_check_contains(
            "server.log",
            required=["CRITICAL worker_01 status=FIXED", "EOF_CHECK=true"],
            forbidden=["status=FAIL", "EOF_CHECK=false"],
        ),
    ),
    # -------------------------------------------------------------------------
    # TIER 2: COMFORTABLE
    # -------------------------------------------------------------------------
    Lesson(
        id="05_text_objects_and_mini_ai",
        tier="Tier 2: Comfortable",
        title="5. Text Objects & mini.ai",
        summary="Edit inside/around quotes, brackets, function calls, and arguments with surgical precision.",
        keymaps=[
            ("ciw / daw", "Change inner word / delete around word"),
            ('ci" / ci( / ci{', "Change inside quotes / parens / braces"),
            ("ciq / cinq / cilq", "mini.ai: change inside ANY quote / NEXT quote / LAST quote"),
            ("cia / daa", "mini.ai: change inner argument / delete around argument"),
            ("cif / daf", "Treesitter + mini.ai: inner / around function"),
        ],
        concepts=[
            "Text objects let you act on semantic chunks without positioning your cursor at the start of the word or bracket.",
            "LazyVim includes mini.ai: 'q' matches any quote (', \", `), 'b' matches any bracket ((), [], {}), and 'a' matches function arguments!",
            "Prefix with 'n' (next) or 'l' (last) — e.g. cin\" jumps to the NEXT quoted string and changes it in one motion.",
        ],
        drill_prompt=[
            "Open snippet.py and use text objects (ci\", daa, ci() to:",
            '  1. Change greeting message from "hello world" to "hello lazyvim" (try ciq).',
            "  2. Delete the unused second argument 'debug=True' from connect() (try daa).",
            "  3. Replace the items inside [...] with 1, 2, 3 (try ci[).",
            "  4. Save & quit (:wq).",
        ],
        files={
            "snippet.py": (
                'greeting = "hello world"\n'
                "conn = connect(host, debug=True, port=5432)\n"
                "numbers = [99, 88, 77]\n"
            ),
        },
        open_file="snippet.py",
        verify=_check_exact(
            "snippet.py",
            (
                'greeting = "hello lazyvim"\n'
                "conn = connect(host, port=5432)\n"
                "numbers = [1, 2, 3]\n"
            ),
        ),
    ),
    Lesson(
        id="06_flash_navigation",
        tier="Tier 2: Comfortable",
        title="6. Teleporting with flash.nvim",
        summary="Jump to any character on screen in 2-3 keystrokes with s, and select Treesitter nodes with S.",
        keymaps=[
            ("s", "Flash jump: type 2 chars + label to teleport anywhere visible"),
            ("S", "Flash Treesitter: label & select syntax blocks"),
            ("f / t / ; / ,", "Single-line find/till char (enhanced by flash!)"),
            ("y + r", "Remote yank with flash (yank text elsewhere without moving!)"),
        ],
        concepts=[
            "LazyVim replaces default 's' with flash.nvim. Press s, type 2 characters of your destination, and hit the highlighted label.",
            "In Operator-pending mode (after d, c, y), press r to perform a REMOTE operation on text anywhere on screen and snap right back!",
            "Try S to visually select an entire function, table, or block via Treesitter.",
        ],
        drill_prompt=[
            "Open scattered.txt and use Flash (s) to jump straight to each 'FIX' token:",
            "  1. Change all 3 occurrences of 'FIX' to 'OK'.",
            "  2. Save & quit (:wq).",
        ],
        files={
            "scattered.txt": (
                "alpha   bravo   charlie   delta   echo\n"
                "foxtrot golf    FIX       india   juliet\n"
                "kilo    lima    mike      nov     oscar\n"
                "papa    quebec  romeo     sierra  FIX\n"
                "tango   uniform victor    whiskey xray\n"
                "FIX     zulu    one       two     three\n"
            ),
        },
        open_file="scattered.txt",
        verify=_check_contains(
            "scattered.txt",
            required=["golf    OK", "sierra  OK", "OK     zulu"],
            forbidden=["FIX"],
        ),
    ),
    Lesson(
        id="07_buffers_windows_format",
        tier="Tier 2: Comfortable",
        title="7. Buffers, Splits & Manual Formatting",
        summary="Manage multiple files with bufferline, window splits, and your manual conform.nvim formatting workflow.",
        keymaps=[
            ("H / L", "Previous / next buffer (bufferline.nvim)"),
            ("<leader>bd / <leader>bb", "Delete current buffer / switch to other buffer"),
            ("<leader>- / <leader>|", "Split horizontally / vertically"),
            ("<C-h/j/k/l>", "Move between splits"),
            ("<leader>cf", "Format buffer manually (your autoformat=false!)"),
            ("<leader>uf", "Toggle autoformat on save"),
        ],
        concepts=[
            "Your options.lua sets vim.g.autoformat = false, so LazyVim won't reformat files unexpectedly on save.",
            "Whenever you DO want to format a file cleanly, press <leader>cf (conform.nvim).",
            "Use <leader>| to open a vertical split, <C-h>/<C-l> to hop between panes, and H/L to cycle open buffers.",
        ],
        drill_prompt=[
            "Combine part_a.txt and part_b.txt into combined.txt:",
            "  1. Open a split (<leader>|) and open part_a.txt + part_b.txt via <leader><space>.",
            "  2. Copy both lines into combined.txt (part_a on line 1, part_b on line 2).",
            "  3. Save & quit (:wqa).",
        ],
        files={
            "combined.txt": "",
            "part_a.txt": "FIRST_HALF=neovim\n",
            "part_b.txt": "SECOND_HALF=lazyvim\n",
        },
        open_file="combined.txt",
        verify=_check_exact(
            "combined.txt",
            "FIRST_HALF=neovim\nSECOND_HALF=lazyvim\n",
        ),
    ),
    Lesson(
        id="08_comments_pairs_todo",
        tier="Tier 2: Comfortable",
        title="8. Comments, Auto-Pairs & TODOs",
        summary="Use ts-comments.nvim, mini.pairs, and todo-comments.nvim for clean code hygiene.",
        keymaps=[
            ("gcc", "Toggle comment on current line"),
            ("gc (Visual)", "Toggle comment on visual selection"),
            ("gco / gcO", "Add comment line below / above"),
            ("]t / [t", "Jump to next / previous TODO comment"),
            ("<leader>st", "Search all TODO/FIXME/HACK comments in project"),
        ],
        concepts=[
            "ts-comments.nvim knows the exact comment syntax even inside embedded languages (like JSX inside TSX).",
            "mini.pairs automatically closes (, [, {, ', \" — just type through the closing char or use <BS> to delete empty pairs.",
            "todo-comments.nvim highlights TODO:, FIXME:, HACK:, NOTE: and lets you jump between them with ]t / [t.",
        ],
        drill_prompt=[
            "Open app.py and:",
            "  1. Comment out the two broken print() lines using Visual mode (V + j + gc) or gcc.",
            "  2. Jump to the TODO with ]t and uncomment the working return statement.",
            "  3. Save & quit (:wq) — drill verifies the script runs cleanly!",
        ],
        files={
            "app.py": (
                "def greet():\n"
                "    print(undefined_var_1)\n"
                "    print(undefined_var_2)\n"
                "    # TODO: uncomment the line below\n"
                '    # return "ready"\n'
                "\n"
                "print(greet())\n"
            ),
        },
        open_file="app.py",
        verify=_verify_python_runs("app.py", "ready"),
    ),
    # -------------------------------------------------------------------------
    # TIER 3: PROFICIENT
    # -------------------------------------------------------------------------
    Lesson(
        id="09_lsp_and_completion",
        tier="Tier 3: Proficient",
        title="9. LSP Navigation & blink.cmp",
        summary="Use Neovim like a full IDE: jump to definitions, inspect hover docs, rename symbols, and use blink.cmp.",
        keymaps=[
            ("gd / gI / gy", "Go to definition / implementation / type definition"),
            ("gr", "Find all references"),
            ("K", "Hover documentation"),
            ("<leader>cr", "LSP Rename symbol across files"),
            ("<leader>ca", "LSP Code Action (quick fixes, imports)"),
            ("<C-space> / <C-y>", "Trigger completion / accept blink.cmp suggestion"),
        ],
        concepts=[
            "LazyVim uses blink.cmp for fast completion and mason.nvim + nvim-lspconfig for language servers.",
            "Use <leader>cr instead of manual find/replace when renaming a variable or function — it is scope-aware!",
            "Use <C-o> after gd to jump straight back to the call site.",
        ],
        drill_prompt=[
            "Open calc.py and:",
            "  1. Rename 'old_add' to 'add_numbers' everywhere (use <leader>cr if an LSP attaches, or * + cw + n.).",
            "  2. Fix the bug in add_numbers so it returns a + b (not a - b).",
            "  3. Save & quit (:wq).",
        ],
        files={
            "calc.py": (
                "def old_add(a, b):\n"
                "    return a - b\n"
                "\n"
                "total = old_add(19, 23)\n"
                "print(total)\n"
            ),
        },
        open_file="calc.py",
        verify=lambda sb: (
            (False, "old_add still appears in calc.py")
            if "old_add" in (sb / "calc.py").read_text(encoding="utf-8")
            else (
                (False, "add_numbers not found in calc.py")
                if "add_numbers" not in (sb / "calc.py").read_text(encoding="utf-8")
                else _verify_python_runs("calc.py", "42")(sb)
            )
        ),
    ),
    Lesson(
        id="10_diagnostics_and_trouble",
        tier="Tier 3: Proficient",
        title="10. Diagnostics & trouble.nvim",
        summary="Navigate errors and warnings rapidly with ]d/[d and Trouble's structured list.",
        keymaps=[
            ("]d / [d", "Next / previous diagnostic"),
            ("]e / [e", "Next / previous error"),
            ("<leader>cd", "Show full diagnostic float for current line"),
            ("<leader>xx", "Toggle Trouble diagnostics (workspace)"),
            ("<leader>xX", "Toggle Trouble diagnostics (current buffer)"),
            ("<leader>cs", "Toggle Trouble document symbols outline"),
        ],
        concepts=[
            "Trouble gives you a clean, foldable list of all diagnostics, symbols, or quickfix items.",
            "Even without opening Trouble, ]e and [e let you bounce directly between errors.",
            "Press <leader>cd when an inline diagnostic message is truncated at the edge of the screen.",
        ],
        drill_prompt=[
            "Open buggy.py and fix the 3 syntax/runtime bugs:",
            "  1. Missing colon on the def line.",
            "  2. Misspelled variable 'reslt' -> 'result'.",
            "  3. Unclosed parenthesis on the final print().",
            "  4. Save & quit (:wq) to verify it prints '120'.",
        ],
        files={
            "buggy.py": (
                "def factorial(n)\n"
                "    result = 1\n"
                "    for i in range(1, n + 1):\n"
                "        reslt *= i\n"
                "    return result\n"
                "\n"
                "print(factorial(5)\n"
            ),
        },
        open_file="buggy.py",
        verify=_verify_python_runs("buggy.py", "120"),
    ),
    Lesson(
        id="11_gitsigns_and_lazygit",
        tier="Tier 3: Proficient",
        title="11. Git Hunks (gitsigns) & Lazygit",
        summary="Review, stage, and revert individual Git hunks right inside Neovim without leaving your buffer.",
        keymaps=[
            ("]h / [h", "Jump to next / previous Git hunk"),
            ("<leader>ghp", "Preview hunk inline"),
            ("<leader>ghs", "Stage hunk"),
            ("<leader>ghr", "Reset (revert) hunk"),
            ("<leader>ghb", "Git blame current line"),
            ("<leader>gg", "Open Lazygit in Snacks floating terminal"),
        ],
        concepts=[
            "gitsigns.nvim shows green/blue/red markers in the sign column for added, modified, and deleted lines.",
            "You can selectively revert a single accidental debug edit with ]h then <leader>ghr without reverting the whole file!",
            "<leader>gg opens Lazygit right over Neovim when you want full commit/rebase control.",
        ],
        drill_prompt=[
            "This sandbox is a real Git repo with 2 modified hunks in config.py:",
            "  1. Jump to the 'DEBUG = True' hunk (]h), preview it (<leader>ghp), and REVERT it (<leader>ghr).",
            "  2. Keep the 'TIMEOUT = 30' change intact.",
            "  3. Save & quit (:wq).",
        ],
        files={
            "config.py": (
                "APP_NAME = 'hemati'\n"
                "DEBUG = False\n"
                "\n"
                "# Network settings\n"
                "HOST = '0.0.0.0'\n"
                "PORT = 8080\n"
                "TIMEOUT = 10\n"
            ),
        },
        init_git=True,
        git_post_commit_files={
            "config.py": (
                "APP_NAME = 'hemati'\n"
                "DEBUG = True\n"
                "\n"
                "# Network settings\n"
                "HOST = '0.0.0.0'\n"
                "PORT = 8080\n"
                "TIMEOUT = 30\n"
            ),
        },
        open_file="config.py",
        verify=_verify_git_hunk,
    ),
    Lesson(
        id="12_grug_far_and_grep",
        tier="Tier 3: Proficient",
        title="12. Project Grep & grug-far Replace",
        summary="Search across an entire repo with snacks live grep and perform multi-file replacements with grug-far.nvim.",
        keymaps=[
            ("<leader>sg", "Live grep across project (snacks)"),
            ("<leader>sw", "Grep word under cursor"),
            ("<leader>sr", "Open grug-far.nvim search & replace"),
            ("<localleader>r (in grug-far)", "Replace all matches"),
            ("<localleader>c (in grug-far)", "Close grug-far"),
        ],
        concepts=[
            "grug-far.nvim gives you an interactive ripgrep-powered buffer where you type Search, Replace, and Files Filter.",
            "You see a live preview of every match across the project before applying replacements.",
            "In LazyVim, <localleader> is '\\' (backslash). Press \\ and wait for which-key inside grug-far to see all actions.",
        ],
        drill_prompt=[
            "Rename the deprecated endpoint '/api/v1/users' to '/api/v2/users' across all 3 files:",
            "  1. Press <leader>sr to open grug-far.",
            "  2. Search: /api/v1/users   Replace: /api/v2/users",
            "  3. Trigger replace (\\r in Normal mode) and save/quit (:wqa).",
        ],
        files={
            "client.js": 'fetch("/api/v1/users").then(r => r.json());\n',
            "routes.js": 'app.get("/api/v1/users", listUsers);\n',
            "test_api.js": 'assert.equal(endpoint, "/api/v1/users");\n',
        },
        open_file="client.js",
        verify=_verify_multi_file_replace(
            ["client.js", "routes.js", "test_api.js"], "/api/v1/users", "/api/v2/users"
        ),
    ),
    # -------------------------------------------------------------------------
    # TIER 4: EXPERT
    # -------------------------------------------------------------------------
    Lesson(
        id="13_registers_and_clipboard",
        tier="Tier 4: Expert",
        title="13. Registers & Remote Clipboard",
        summary="Stop losing yanks when deleting text! Master numbered, named, black-hole, and clipboard registers.",
        keymaps=[
            ('"0p', "Paste your LAST YANK (even after dd/x overwrote the default register!)"),
            ('"_dd / "_dw', "Delete into the black-hole register (doesn't touch yank)"),
            ('"ayy / "ap', "Yank into named register 'a' / paste from register 'a'"),
            ('"+y / "+p', "Yank to / paste from system clipboard (works via remote_clipboard.lua!)"),
            ("<leader>s\"", "Browse & paste from all registers (snacks picker)"),
        ],
        concepts=[
            "Every d/c/x overwrites the unnamed register (\"). That's why yanking a line, deleting another, and pressing p pastes the deleted line!",
            'Fix: use "0p to paste your last yank, OR delete with "_dd into the black-hole register.',
            "Your config includes remote_clipboard.lua, so system clipboard yanks work seamlessly even over SSH.",
        ],
        drill_prompt=[
            "Open swap.txt and:",
            '  1. Yank line 1 into register a ("ayy) and line 3 into register b ("byy).',
            "  2. Replace line 1 with line 3's text and line 3 with line 1's text (leaving line 2 untouched).",
            "  3. Delete line 4 ('JUNK') using \"_dd.",
            "  4. Save & quit (:wq).",
        ],
        files={
            "swap.txt": "TOP_ITEM\nMIDDLE_ITEM\nBOTTOM_ITEM\nJUNK\n",
        },
        open_file="swap.txt",
        verify=_check_exact("swap.txt", "BOTTOM_ITEM\nMIDDLE_ITEM\nTOP_ITEM\n"),
    ),
    Lesson(
        id="14_macros_and_visual_block",
        tier="Tier 4: Expert",
        title="14. Macros & Visual Block Mode",
        summary="Automate repetitive edits across dozens of lines in seconds using q/@ macros and <C-v>.",
        keymaps=[
            ("qa ... q", "Start recording macro into register 'a' ... stop recording"),
            ("@a / @@", "Play macro 'a' / repeat last played macro"),
            ("<N>@a", "Run macro 'a' N times"),
            ("<C-v> ... I / A", "Visual Block select -> insert at start / append at end of every line"),
            (":'<,'>norm @a", "Run macro 'a' on every visually selected line"),
        ],
        concepts=[
            "Golden rule of macros: start with 0 or ^ so the macro behaves identically regardless of cursor column, and end with j if you plan to run 10@a.",
            "You can also visually select lines (V) and run :norm @a — Neovim applies the macro to each selected line automatically.",
            "Visual Block (<C-v>) lets you edit columns directly (e.g., <C-v>5jI\" <Esc> prepends a quote to 6 lines).",
        ],
        drill_prompt=[
            "Open users.txt (6 CSV lines like 'alice,admin') and convert EVERY line into JSON:",
            '  Example: alice,admin  ->  {"name": "alice", "role": "admin"}',
            "  Tip: record a macro on line 1 (qa0i{\"name\": \"<Esc>f,s\", \"role\": \"<Esc>A\"}<Esc>jq), then run 5@a!",
            "  Save & quit (:wq) to auto-validate all 6 JSON objects.",
        ],
        files={
            "users.txt": (
                "alice,admin\n"
                "bob,editor\n"
                "carol,viewer\n"
                "dave,admin\n"
                "eve,editor\n"
                "frank,viewer\n"
            ),
        },
        open_file="users.txt",
        verify=_verify_json_lines(
            "users.txt",
            [
                {"name": "alice", "role": "admin"},
                {"name": "bob", "role": "editor"},
                {"name": "carol", "role": "viewer"},
                {"name": "dave", "role": "admin"},
                {"name": "eve", "role": "editor"},
                {"name": "frank", "role": "viewer"},
            ],
        ),
    ),
    Lesson(
        id="15_quickfix_and_sessions",
        tier="Tier 4: Expert",
        title="15. Quickfix Lists, :cdo & Sessions",
        summary="Batch-edit across search results with quickfix + :cdo, and resume workspaces with persistence.nvim.",
        keymaps=[
            ("<C-q> (in snacks picker)", "Send picker results to the Quickfix list"),
            ("]q / [q", "Next / previous Quickfix item"),
            ("<leader>xq", "Open Quickfix list in Trouble"),
            (":cdo s/old/new/g | update", "Run a command on EVERY Quickfix match and save"),
            ("<leader>qs / <leader>ql", "Restore session for current dir / last session"),
        ],
        concepts=[
            "Quickfix + :cdo is one of Vim's ultimate power moves: grep with <leader>sg, press <C-q> to send hits to quickfix, then run :cdo or :cfdo.",
            "persistence.nvim automatically saves your open buffers, splits, and working directory per project.",
            "Next time you launch nvim in a repo, press s on the Snacks dashboard (or <leader>qs) to pick up right where you left off.",
        ],
        drill_prompt=[
            "Replace 'OLD_CONST' with 'NEW_CONST' across mod1.py and mod2.py:",
            "  Try: <leader>sg -> OLD_CONST -> <C-q> -> :cfdo %s/OLD_CONST/NEW_CONST/g | update",
            "  (Or use <leader>sr / manual edits), then :wqa.",
        ],
        files={
            "mod1.py": "VALUE = OLD_CONST + 1\n",
            "mod2.py": "OTHER = OLD_CONST * 2\n",
        },
        open_file="mod1.py",
        verify=_verify_multi_file_replace(
            ["mod1.py", "mod2.py"], "OLD_CONST", "NEW_CONST"
        ),
    ),
    Lesson(
        id="16_customizing_lazyvim",
        tier="Tier 4: Expert",
        title="16. Mastering & Customizing Your LazyVim",
        summary="Own your config: :Lazy, :LazyExtras, :Mason, :checkhealth, and your new learning plugins.",
        keymaps=[
            ("<leader>l", "Open Lazy.nvim plugin manager UI (U to update, X to clean)"),
            (":LazyExtras", "Enable curated language/tool packs (Python, TypeScript, Docker, etc.)"),
            ("<leader>cm", "Open Mason (install/update LSPs, formatters, linters)"),
            (":checkhealth", "Diagnose Neovim / provider / treesitter health"),
            (":VimBeGood / :Tutor", "Built-in drills now enabled in your config!"),
            ("<leader>uH", "Toggle Hardtime.nvim habit coach on/off"),
        ],
        concepts=[
            "Your config lives in ~/src/dots/config/nvim/lua/:",
            "  - config/options.lua  -> Vim options (relativenumber, autoformat, scrolloff)",
            "  - config/keymaps.lua  -> Your personal keymaps",
            "  - plugins/*.lua       -> Drop any .lua file returning a lazy.nvim plugin spec!",
            "Use :LazyExtras to add full language support (e.g. lang.python, lang.typescript, lang.json) in one keypress.",
        ],
        drill_prompt=[
            "Capstone drill! Open capstone.py and:",
            "  1. Change 'status = \"novice\"' to 'status = \"expert\"' (use ciq).",
            "  2. Fix the list [1, 2, 999] -> [1, 2, 3] (use s to flash-jump + cw).",
            "  3. Uncomment the final print line (gcc).",
            "  4. Save & quit (:wq) to graduate!",
        ],
        files={
            "capstone.py": (
                'status = "novice"\n'
                "levels = [1, 2, 999]\n"
                '# print(f"{status}:{sum(levels)}")\n'
            ),
        },
        open_file="capstone.py",
        verify=_verify_python_runs("capstone.py", "expert:6"),
    ),
]
