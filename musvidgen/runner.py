from __future__ import annotations

import subprocess
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable


class RunnerError(RuntimeError):
    """Raised when FFmpeg fails."""


def run_command(command: Iterable[str]) -> None:
    process = subprocess.Popen(
        list(command),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    if process.stdout:
        for line in process.stdout:
            print(line, end="")
    return_code = process.wait()
    if return_code != 0:
        raise RunnerError(f"FFmpeg exited with code {return_code}")
