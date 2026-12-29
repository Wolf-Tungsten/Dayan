#!/usr/bin/env python3

import argparse
from pathlib import Path
import subprocess

SUBMODULES_MAP = {
    "./": [None],
    "deps/rocket-chip": [
        "dependencies/cde",
        "dependencies/diplomacy",
        "dependencies/hardfloat",
    ],
}

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def run_git(module_path: Path, args: list[str]) -> None:
    subprocess.run(
        ["git", "-C", str(module_path), *args],
        check=True,
    )


def update_submodules(rtl_only: bool) -> None:
    for module_name, submodules in SUBMODULES_MAP.items():
        module_path = PROJECT_ROOT / module_name

        run_git(module_path, ["submodule", "sync"])

        for submodule in submodules:
            cmd = ["submodule", "update", "--init", "--progress"]
            if submodule is not None:
                cmd.append(submodule)
            run_git(module_path, cmd)

    if not rtl_only:
        run_git(PROJECT_ROOT / "deps/RVTNG", [
            "-c", "submodule.csrc/DRAMsim3.url=https://github.com/OpenDayan/DRAMsim3.git",
            "submodule", "update", "--init", "--progress", "csrc/DRAMsim3",
        ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rtl-only", action="store_true")
    update_submodules(parser.parse_args().rtl_only)
