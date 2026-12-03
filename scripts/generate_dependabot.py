#!/usr/bin/env python3
"""Generate .github/dependabot.yml tailored to the target repository's ecosystems."""
from __future__ import annotations

import os
import re
import sys

# Dependabot のチェック日時（毎週月曜 12:00，日本時間）
SCHEDULE_INTERVAL = "weekly"
SCHEDULE_DAY = "monday"
SCHEDULE_TIME = "12:00"
SCHEDULE_TIMEZONE = "Asia/Tokyo"
# 公開から何日たった版だけを提案するか（乗っ取られた直後の版を避ける）
COOLDOWN_DAYS = 7
# 同時に開いておく PR の上限
OPEN_PULL_REQUESTS_LIMIT = 5
# GitHub のユーザー名の形式（英数字とハイフン，先頭は英数字，最大39文字）
GITHUB_LOGIN_PATTERN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")


def detect_ecosystems(repo_root: str) -> list[tuple[str, str]]:
    ecosystems: list[tuple[str, str]] = [("github-actions", "/")]

    if os.path.isfile(os.path.join(repo_root, "package.json")):
        # bun.lock（テキスト形式）のみ公式 Dependabot "bun" エコシステム対象．bun.lockb 等は npm 扱い
        if os.path.isfile(os.path.join(repo_root, "bun.lock")):
            ecosystems.append(("bun", "/"))
        else:
            ecosystems.append(("npm", "/"))

    if os.path.isfile(os.path.join(repo_root, "uv.lock")):
        ecosystems.append(("uv", "/"))
    elif any(
        os.path.isfile(os.path.join(repo_root, f))
        for f in ("pyproject.toml", "requirements.txt", "requirements-dev.txt", "setup.py")
    ):
        ecosystems.append(("pip", "/"))

    if os.path.isfile(os.path.join(repo_root, "Package.swift")):
        ecosystems.append(("swift", "/"))

    if os.path.isfile(os.path.join(repo_root, "pubspec.yaml")):
        ecosystems.append(("pub", "/"))

    if not os.path.isdir(os.path.join(repo_root, "ProjectSettings")):
        if any(
            e.endswith((".sln", ".slnx", ".csproj", ".fsproj"))
            and os.path.isfile(os.path.join(repo_root, e))
            for e in os.listdir(repo_root)
        ):
            ecosystems.append(("nuget", "/"))

    if any(
        (e == "Dockerfile" or e.startswith("Dockerfile.") or e.endswith(".Dockerfile"))
        and os.path.isfile(os.path.join(repo_root, e))
        for e in os.listdir(repo_root)
    ):
        ecosystems.append(("docker", "/"))

    if os.path.isfile(os.path.join(repo_root, "Gemfile")):
        ecosystems.append(("bundler", "/"))

    return ecosystems


def is_valid_github_login(login: str) -> bool:
    """担当者として YAML へ書き出しても安全な GitHub ユーザー名かを判定する．"""
    return GITHUB_LOGIN_PATTERN.fullmatch(login) is not None


def render_dependabot_yaml(ecosystems: list[tuple[str, str]], assignee: str | None = None) -> str:
    lines = [
        "version: 2",
        "updates:",
    ]
    for eco, directory in ecosystems:
        lines.extend([
            f'  - package-ecosystem: "{eco}"',
            f'    directory: "{directory}"',
            "    schedule:",
            f'      interval: "{SCHEDULE_INTERVAL}"',
            f'      day: "{SCHEDULE_DAY}"',
            f'      time: "{SCHEDULE_TIME}"',
            f'      timezone: "{SCHEDULE_TIMEZONE}"',
            "    cooldown:",
            f"      default-days: {COOLDOWN_DAYS}",
            f"    open-pull-requests-limit: {OPEN_PULL_REQUESTS_LIMIT}",
        ])
        if assignee:
            lines.extend([
                "    assignees:",
                f'      - "{assignee}"',
            ])
        lines.extend([
            "    groups:",
            "      minor-and-patch:",
            "        update-types:",
            '          - "minor"',
            '          - "patch"',
        ])
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str]) -> tuple[str, str | None]:
    """コマンドライン引数から対象ディレクトリと担当者を取り出す．"""
    usage = "Usage: generate_dependabot.py <repo_root> [--assignee <github-username>]"
    if len(argv) < 2:
        print(usage, file=sys.stderr)
        sys.exit(2)
    repo_root = argv[1]
    assignee: str | None = None
    rest = argv[2:]
    while rest:
        if rest[0] == "--assignee" and len(rest) >= 2:
            assignee = rest[1].strip() or None
            rest = rest[2:]
        else:
            print(usage, file=sys.stderr)
            sys.exit(2)
    if assignee is not None and not is_valid_github_login(assignee):
        print(f"[generate_dependabot] Warning: invalid GitHub username {assignee!r}; assignees omitted.", file=sys.stderr)
        assignee = None
    return repo_root, assignee


def main() -> None:
    repo_root, assignee = parse_args(sys.argv)
    ecosystems = detect_ecosystems(repo_root)
    sys.stdout.write(render_dependabot_yaml(ecosystems, assignee))


if __name__ == "__main__":
    main()
