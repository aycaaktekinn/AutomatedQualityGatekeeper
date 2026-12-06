"""Phase 4 (iii): McCabe complexity per module for our own code, as a Markdown report.

Usage (from backend/):  python scripts/complexity_report.py > ../docs/phase4/mccabe-report.md

Uses the same tools as the product: Radon for Python, Lizard for TypeScript.
"""

from __future__ import annotations

import subprocess  # nosec B404 - fixed argument list, used only to read the commit id
import sys
from pathlib import Path

import lizard
from radon.complexity import cc_visit
from radon.metrics import mi_visit

ROOT = Path(__file__).resolve().parents[2]
LIMIT = 10


def band(cc: int) -> str:
    return "simple (1-5)" if cc <= 5 else "moderate (6-10)" if cc <= LIMIT else "complex (11+)"


def python_modules() -> list[tuple[str, list[tuple[str, int]], float]]:
    rows = []
    for path in sorted((ROOT / "backend" / "app").rglob("*.py")):
        code = path.read_text(encoding="utf-8")
        functions = [(b.fullname, b.complexity) for b in cc_visit(code) if b.letter != "C"]
        rows.append((path.relative_to(ROOT / "backend").as_posix(), functions, mi_visit(code, multi=True)))
    return rows


def ts_modules() -> list[tuple[str, list[tuple[str, int]], float | None]]:
    rows = []
    src = ROOT / "frontend" / "src"
    for path in sorted([*src.rglob("*.ts"), *src.rglob("*.tsx")]):
        info = lizard.analyze_file(str(path))
        functions = [(f.name, f.cyclomatic_complexity) for f in info.function_list]
        rows.append((path.relative_to(ROOT / "frontend").as_posix(), functions, None))
    return rows


def table(title: str, rows, with_mi: bool) -> tuple[str, list[int]]:
    out = [f"## {title}", "", "| Module | Functions | Average | Max | Most complex | " +
           ("Maintainability index |" if with_mi else ""),
           "| --- | --- | --- | --- | --- |" + (" --- |" if with_mi else "")]
    every: list[int] = []
    for name, functions, mi in rows:
        if not functions:
            continue
        values = [cc for _, cc in functions]
        every += values
        top_name, top_cc = max(functions, key=lambda f: f[1])
        average = sum(values) / len(values)
        line = f"| `{name}` | {len(values)} | {average:.2f} | {max(values)} | `{top_name}` ({top_cc}) |"
        out.append(line + (f" {mi:.1f} |" if with_mi else ""))
    out += ["", f"**Total:** {len(every)} functions, average {sum(every) / len(every):.2f}, max {max(every)}; "
            + ", ".join(f"{label}: {sum(1 for v in every if band(v) == label)}"
                        for label in ("simple (1-5)", "moderate (6-10)", "complex (11+)")), ""]
    return "\n".join(out), every


def main() -> int:
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],  # noqa: S603 S607
                            capture_output=True, text=True, check=False).stdout.strip()  # nosec B603 B607
    backend, b_values = table("Backend (Python, Radon)", python_modules(), with_mi=True)
    frontend, f_values = table("Frontend (TypeScript, Lizard)", ts_modules(), with_mi=False)
    over = sum(1 for v in b_values + f_values if v > LIMIT)
    print(f"# McCabe complexity per module\n\nCommit `{commit}` · limit {LIMIT} per function "
          f"(CI gate) · functions over the limit: **{over}**\n")
    print(backend)
    print(frontend)
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main())
