#!/usr/bin/env python3
"""
policy_gate.py — CI enforcement for the creative-suites-ai-pipeline workspace.

Modes
-----
PR mode (default, used by .github/workflows/policy-gates.yml):
  Reads PR metadata from files (preferred) or env vars:
    PR_BODY_FILE     path to file containing the PR body
    PR_LABELS_FILE   path to file containing comma-separated labels
    PR_FILES_FILE    path to file containing newline-separated changed paths
    PR_COMMITS_FILE  path to file containing "sha|author|email|message" lines
    PR_SIZE_FILE     path to file containing "additions deletions"
  Inline fallbacks: PR_BODY, PR_LABELS, PR_FILES, PR_COMMITS, PR_SIZE.

  Checks (each failing check = one ::error:: annotation + non-zero exit):
    G1  Required PR sections present: Out-of-scope, Dependency justification,
        Secondary model verification, Risk and rollback.
    G2  HANDOFF.md is among changed files.
    G3  PR size cap: <= 40 changed files and <= 1200 changed lines,
        unless label `size-exempt`.
    G4  If dependency manifests changed -> "Dependency justification" section
        must contain at least one non-placeholder line that is not "None".
    G5  If test/CI paths changed -> label `test-change-approved` required.
    G6  If architecture paths changed -> an ADR file (DECISIONS/ADR-*) must be
        among changed files, unless label `decision-exempt`.
    G7  Commit identity: every commit authored by
        "Manas Ranjan" <iammanas17@gmail.com>  (owner's no-bot-history rule)
        and no "Co-Authored-By:" / "Generated-by" trailers in messages.

Self-test mode:
  python scripts/ci/policy_gate.py --selftest
  Runs unit checks of the rule engine itself (used by CI Smoke).
"""

from __future__ import annotations

import os
import re
import sys

EXIT_OK = 0
EXIT_FAIL = 1

OWNER_NAME = "Manas Ranjan"
OWNER_EMAIL = "iammanas17@gmail.com"

REQUIRED_SECTIONS = [
    "outofscope",
    "dependencyjustification",
    "secondarymodelverification",
    "riskandrollback",
]

SECTION_ALIASES = {
    "outofscope": ["out-of-scope", "out of scope", "outofscope"],
    "dependencyjustification": ["dependency justification", "dependencyjustification"],
    "secondarymodelverification": [
        "secondary model verification",
        "secondarymodelverification",
        "secondary verification",
    ],
    "riskandrollback": ["risk and rollback", "riskandrollback", "risk & rollback"],
}

DEPENDENCY_MANIFESTS = (
    "requirements.txt",
    "requirements-dev.txt",
    "pyproject.toml",
    "poetry.lock",
    "Pipfile",
    "Pipfile.lock",
    "package.json",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "constraints.txt",
)

TEST_CI_PREFIXES = (
    ".github/",
    "scripts/ci/",
    "tests/",
)

ARCH_PREFIXES = (
    "agents/",
    "workspace/",
    "docs/",
    "scripts/ci/",
    ".github/workflows/",
)

ADR_PATTERN = re.compile(r"^DECISIONS/ADR-.*\.md$")

FORBIDDEN_TRAILERS = re.compile(
    r"^(co-authored-by|generated-by|generated-with|assisted-by)\s*:", re.IGNORECASE
)

MAX_FILES = 40
MAX_LINES = 1200


# --------------------------------------------------------------------------- io


def _read_source(file_env: str, inline_env: str, fallback: str = "") -> str:
    path = os.environ.get(file_env)
    if path and os.path.isfile(path):
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    inline = os.environ.get(inline_env)
    if inline is not None:
        return inline
    return fallback


def load_pr_data() -> dict:
    body = _read_source("PR_BODY_FILE", "PR_BODY")
    labels = [
        x.strip()
        for x in _read_source("PR_LABELS_FILE", "PR_LABELS").replace("\n", ",").split(",")
        if x.strip()
    ]
    files = [
        x.strip()
        for x in _read_source("PR_FILES_FILE", "PR_FILES").splitlines()
        if x.strip()
    ]
    commits = []
    for line in _read_source("PR_COMMITS_FILE", "PR_COMMITS").splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split("|")
        sha = parts[0] if parts else ""
        name = parts[1] if len(parts) > 1 else ""
        email = parts[2] if len(parts) > 2 else ""
        message = "|".join(parts[3:]) if len(parts) > 3 else ""
        commits.append({"sha": sha, "name": name, "email": email, "message": message})
    size_parts = _read_source("PR_SIZE_FILE", "PR_SIZE").split()
    additions = int(size_parts[0]) if len(size_parts) > 0 and size_parts[0].isdigit() else 0
    deletions = int(size_parts[1]) if len(size_parts) > 1 and size_parts[1].isdigit() else 0
    return {
        "body": body.replace("\r\n", "\n"),
        "labels": {l.lower() for l in labels},
        "files": files,
        "commits": commits,
        "additions": additions,
        "deletions": deletions,
    }


# ----------------------------------------------------------------- body parsing


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def split_sections(body: str) -> dict:
    """Split a markdown PR body into {normalized_heading: [lines]} chunks."""
    sections: dict = {}
    current = "_preamble"
    sections[current] = []
    for line in body.splitlines():
        heading = re.match(r"^#{1,6}\s+(.*)$", line)
        if heading:
            current = _normalize(heading.group(1))
            sections.setdefault(current, [])
        else:
            sections[current].append(line)
    return sections


def _find_section(sections: dict, canonical: str) -> tuple[str, list] | None:
    for alias in SECTION_ALIASES[canonical]:
        key = _normalize(alias)
        if key in sections:
            return key, sections[key]
    return None


def section_lines(sections: dict, canonical: str) -> list | None:
    found = _find_section(sections, canonical)
    return found[1] if found else None


def meaningful_lines(lines: list) -> list:
    """Non-empty lines that are not html comments or template placeholders."""
    out = []
    in_comment = False
    for raw in lines:
        line = raw.strip()
        if in_comment:
            if "-->" in line:
                in_comment = False
            continue
        if line.startswith("<!--"):
            if "-->" not in line:
                in_comment = True
            continue
        if line.startswith("- [") and line.endswith("]") and "bookkeeping" in line.lower():
            continue  # template checklist markers
        if line:
            out.append(line)
    return out


# ---------------------------------------------------------------------- checks


def check_sections(body: str) -> list[str]:
    errors = []
    sections = split_sections(body)
    for req in REQUIRED_SECTIONS:
        if _find_section(sections, req) is None:
            pretty = SECTION_ALIASES[req][0].title()
            errors.append(f"G1: PR body missing required section: '{pretty}'")
    return errors


def check_handoff(files: list) -> list[str]:
    if not any(f == "HANDOFF.md" or f.startswith("HANDOFF") for f in files):
        return ["G2: HANDOFF.md must be updated in this PR (context persistence rule)."]
    return []


def check_size(files: list, additions: int, deletions: int, labels: set) -> list[str]:
    if "size-exempt" in labels:
        return []
    errors = []
    if len(files) > MAX_FILES:
        errors.append(f"G3: {len(files)} changed files exceeds cap of {MAX_FILES} (split the PR or add `size-exempt`).")
    total = additions + deletions
    if total > MAX_LINES:
        errors.append(f"G3: {total} changed lines exceeds cap of {MAX_LINES} (split the PR or add `size-exempt`).")
    return errors


def check_dependency_manifests(files: list, body: str) -> list[str]:
    changed = [f for f in files if os.path.basename(f) in DEPENDENCY_MANIFESTS]
    if not changed:
        return []
    sections = split_sections(body)
    lines = section_lines(sections, "dependencyjustification")
    if lines is None:
        return ["G4: dependency manifests changed but PR has no 'Dependency justification' section."]
    content = [l for l in meaningful_lines(lines) if l.lower() not in {"none", "n/a", "none."}]
    if not content:
        return [
            "G4: dependency manifests changed "
            f"({', '.join(changed)}) but 'Dependency justification' is empty/placeholder."
        ]
    return []


def check_test_ci_approval(files: list, labels: set) -> list[str]:
    changed = [f for f in files if f.startswith(TEST_CI_PREFIXES)]
    if changed and "test-change-approved" not in labels:
        return [
            "G5: test/CI files changed ("
            + ", ".join(changed[:5])
            + ") — label `test-change-approved` is required."
        ]
    return []


def check_architecture_adr(files: list, labels: set) -> list[str]:
    if "decision-exempt" in labels:
        return []
    changed_arch = [f for f in files if f.startswith(ARCH_PREFIXES)]
    has_adr = any(ADR_PATTERN.match(f) for f in files)
    if changed_arch and not has_adr:
        return [
            "G6: architecture paths changed ("
            + ", ".join(changed_arch[:5])
            + ") — a DECISIONS/ADR-*.md update must be in this PR (or label `decision-exempt`)."
        ]
    return []


def check_commit_identity(commits: list) -> list[str]:
    errors = []
    for c in commits:
        if c["name"].strip() != OWNER_NAME or c["email"].strip().lower() != OWNER_EMAIL:
            errors.append(
                f"G7: commit {c['sha'][:10] or '(unknown)'} authored by "
                f"'{c['name']} <{c['email']}>' — every commit must be "
                f"'{OWNER_NAME} <{OWNER_EMAIL}>' (no bot identities)."
            )
        for line in c["message"].split("\\n"):
            if FORBIDDEN_TRAILERS.match(line.strip()):
                errors.append(
                    f"G7: commit {c['sha'][:10] or '(unknown)'} carries a forbidden "
                    f"trailer: {line.strip()!r} (no Co-Authored-By / Generated-by)."
                )
    return errors


def run_gates(pr: dict) -> list[str]:
    errors = []
    errors += check_sections(pr["body"])
    errors += check_handoff(pr["files"])
    errors += check_size(pr["files"], pr["additions"], pr["deletions"], pr["labels"])
    errors += check_dependency_manifests(pr["files"], pr["body"])
    errors += check_test_ci_approval(pr["files"], pr["labels"])
    errors += check_architecture_adr(pr["files"], pr["labels"])
    errors += check_commit_identity(pr["commits"])
    return errors


# --------------------------------------------------------------------- selftest


def _selftest() -> int:
    failures = []

    def expect(cond: bool, label: str) -> None:
        if not cond:
            failures.append(label)

    good_body = "\n".join(
        [
            "## Summary",
            "does the thing",
            "## Out-of-scope",
            "nothing else",
            "## Dependency justification",
            "None",
            "## Secondary model verification",
            "checked vs docs",
            "## Risk and rollback",
            "revert commit",
        ]
    )

    expect(not check_sections(good_body), "sections: clean body should pass")
    expect(check_sections("no sections here"), "sections: missing sections should fail")

    expect(not check_handoff(["HANDOFF.md", "x.py"]), "handoff: present should pass")
    expect(check_handoff(["x.py"]), "handoff: absent should fail")

    expect(not check_size(["a"] * 40, 600, 600, set()), "size: at-cap should pass")
    expect(check_size(["a"] * 41, 0, 0, set()), "size: over-files should fail")
    expect(check_size(["a"], 1201, 0, set()), "size: over-lines should fail")
    expect(not check_size(["a"] * 100, 99999, 0, {"size-exempt"}), "size: exempt label should pass")

    expect(not check_dependency_manifests(["README.md"], good_body), "dep: no manifest change passes")
    expect(
        check_dependency_manifests(["requirements.txt"], good_body),
        "dep: manifest change with 'None' justification should fail",
    )
    ok_dep_body = good_body.replace("## Dependency justification\nNone", "## Dependency justification\nwe need pydantic for X")
    expect(not check_dependency_manifests(["requirements.txt"], ok_dep_body), "dep: justified should pass")

    expect(not check_test_ci_approval(["src/a.py"], set()), "testci: normal file passes")
    expect(check_test_ci_approval([".github/workflows/ci.yml"], set()), "testci: workflow change without label fails")
    expect(
        not check_test_ci_approval([".github/workflows/ci.yml"], {"test-change-approved"}),
        "testci: approved label passes",
    )

    expect(not check_architecture_adr(["src/a.py"], set()), "arch: normal file passes")
    expect(check_architecture_adr(["agents/01-hardware-compute/notes.md"], set()), "arch: agent path change without ADR fails")
    expect(
        not check_architecture_adr(
            ["agents/01-hardware-compute/notes.md", "DECISIONS/ADR-0002-x.md"], set()
        ),
        "arch: with ADR passes",
    )
    expect(
        not check_architecture_adr(["agents/01/a.md"], {"decision-exempt"}),
        "arch: exempt label passes",
    )

    good_commit = {"sha": "a" * 40, "name": OWNER_NAME, "email": OWNER_EMAIL, "message": "feat: x"}
    bad_commit = {"sha": "b" * 40, "name": "github-actions[bot]", "email": "41898282+github-actions[bot]@users.noreply.github.com", "message": "chore"}
    trailer_commit = {"sha": "c" * 40, "name": OWNER_NAME, "email": OWNER_EMAIL, "message": "feat: x\\n\\nCo-Authored-By: Bot <bot@example.com>"}
    expect(not check_commit_identity([good_commit]), "identity: owner commit passes")
    expect(check_commit_identity([bad_commit]), "identity: bot commit fails")
    expect(check_commit_identity([trailer_commit]), "identity: co-authored-by trailer fails")

    if failures:
        print("SELFTEST FAILURES:")
        for f in failures:
            print(f"  - {f}")
        return EXIT_FAIL
    print("selftest: all gate rules OK")
    return EXIT_OK


# ------------------------------------------------------------------------ main


def main() -> int:
    if "--selftest" in sys.argv:
        return _selftest()

    pr = load_pr_data()
    if not pr["files"] and not pr["body"] and not pr["commits"]:
        print("::error::policy_gate ran without PR data (missing PR_*_FILE/PR_* inputs)")
        return EXIT_FAIL

    errors = run_gates(pr)

    print(f"policy_gate: {len(pr['files'])} files, +{pr['additions']}/-{pr['deletions']}, "
          f"{len(pr['commits'])} commits, labels={sorted(pr['labels']) or 'none'}")
    for e in errors:
        print(f"::error::{e}")
    if errors:
        print(f"RESULT: FAIL ({len(errors)} gate violation(s))")
        return EXIT_FAIL
    print("RESULT: PASS — all policy gates green")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
