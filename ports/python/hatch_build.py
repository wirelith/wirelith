# SPDX-License-Identifier: MIT

"""Puts the repository's LICENSE and NOTICE in the wheel.

In a checkout they are at the root of the repository, two folders up. In the sdist they are
beside pyproject.toml, so a wheel built from the sdist finds them there. They aren't copied into
this folder, because the copyright holder's name may appear in the repository only in the root
files.
"""

from pathlib import Path
from typing import Any

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class LegalFiles(BuildHookInterface):
    def initialize(self, version: str, build_data: dict[str, Any]) -> None:
        root = Path(self.root)
        for name in ("LICENSE", "NOTICE"):
            found = [p for p in (root / name, root.parent.parent / name) if p.is_file()]
            if not found:
                raise FileNotFoundError(f"{name} is neither beside pyproject.toml nor at the repository root")
            build_data["force_include"][str(found[0])] = f"wirelith/{name}"
