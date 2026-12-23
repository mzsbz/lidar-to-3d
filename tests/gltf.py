"""Runs the official glTF validator of the Khronos Group on a GLB."""

import json
import subprocess
from pathlib import Path

VERSION = "2.0.0-dev.3.10"  # as in nix/gltf-validator.nix


def assert_valid(path: Path) -> None:
    """Fail on any error or warning, and when the validator is missing or gives no report.

    Its exit code is not used: a build of it that did nothing ended with 0 for every file.
    """
    try:
        result = subprocess.run(["gltf_validator", path], capture_output=True, text=True)
    except FileNotFoundError:
        raise AssertionError(
            "gltf_validator was not found. The development shell provides it: nix develop"
        ) from None
    try:
        report = json.loads(result.stdout)
        version, issues = report["validatorVersion"], report["issues"]
        found = issues["numErrors"] + issues["numWarnings"]
        messages = issues["messages"]
    except (ValueError, KeyError, TypeError):
        raise AssertionError(
            f"gltf_validator gave no report for {path}: {result.stdout[:500]!r} {result.stderr}"
        ) from None
    assert version == VERSION, f"gltf_validator has the version {version}"
    assert not issues["truncated"], f"the report on {path} is not complete"
    # 0 is an error, 1 a warning. Remarks below that are allowed.
    serious = [message for message in messages if message["severity"] <= 1]
    assert found == len(serious) == 0, f"{path} is not valid: {json.dumps(serious, indent=1)}"
