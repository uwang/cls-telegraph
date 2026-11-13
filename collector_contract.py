#!/usr/bin/env python3
"""Validate the machine-readable contract between cls-telegraph and its consumer."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

CONTRACT_MIN_VERSION = 1
CONTRACT_MAX_VERSION = 1
SUPPORTED_CAPABILITIES = frozenset({
    "archive-cli-v1",
    "dated-markdown-output-v1",
    "fetch-timeout-env-v1",
    "output-directory-v1",
})


def check_contract(repo: Path, collector_commit: str | None = None) -> dict[str, object]:
    path = repo / ".github/ingest-contract.json"
    errors: list[str] = []
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        manifest = {}
        errors.append(f"缺少契约清单：{path}")
    except json.JSONDecodeError as exc:
        manifest = {}
        errors.append(f"契约清单不是有效 JSON：{exc}")
    if not isinstance(manifest, dict):
        manifest = {}
        errors.append("契约清单根节点必须是对象")

    version = manifest.get("collector_contract_version")
    pinned_commit = manifest.get("collector_commit")
    required = manifest.get("collector_required_capabilities")

    if not isinstance(version, int) or isinstance(version, bool):
        errors.append("collector_contract_version 必须是整数")
    elif not CONTRACT_MIN_VERSION <= version <= CONTRACT_MAX_VERSION:
        errors.append(
            f"采集器契约版本 {version} 不在支持范围 "
            f"{CONTRACT_MIN_VERSION}..{CONTRACT_MAX_VERSION}"
        )

    if not isinstance(pinned_commit, str) or not re.fullmatch(r"[0-9a-f]{40}", pinned_commit):
        errors.append("collector_commit 必须是小写的 40 位十六进制 SHA")
    elif collector_commit is not None and pinned_commit != collector_commit.lower():
        errors.append(
            f"采集器 commit 不匹配：知识库固定 {pinned_commit}，实际检出 {collector_commit}"
        )

    required_capabilities: list[str] = []
    if not isinstance(required, list) or not all(isinstance(item, str) for item in required):
        errors.append("collector_required_capabilities 必须是字符串数组")
    else:
        required_capabilities = required
        if len(required) != len(set(required)):
            errors.append("collector_required_capabilities 不得包含重复项")
        missing = sorted(set(required) - SUPPORTED_CAPABILITIES)
        if missing:
            errors.append("采集器缺少能力：" + "、".join(missing))

    return {
        "status": "compatible" if not errors else "incompatible",
        "knowledge_collector_contract_version": version,
        "collector_contract_versions": {
            "min": CONTRACT_MIN_VERSION,
            "max": CONTRACT_MAX_VERSION,
        },
        "knowledge_collector_commit": pinned_commit,
        "actual_collector_commit": collector_commit,
        "required_capabilities": sorted(required_capabilities),
        "supported_capabilities": sorted(SUPPORTED_CAPABILITIES),
        "errors": errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="验证知识库与 cls-telegraph 的版本契约")
    parser.add_argument("--repo", type=Path, required=True, help="知识库 checkout 路径")
    parser.add_argument("--collector-commit", help="实际检出的采集器完整 commit SHA")
    parser.add_argument("--json-output", help="将结果写入 JSON 文件")
    args = parser.parse_args()
    result = check_contract(args.repo.resolve(), args.collector_commit)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    print(rendered)
    if args.json_output:
        Path(args.json_output).write_text(rendered + "\n", encoding="utf-8")
    if result["status"] != "compatible":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
