"""Enforce an exact upstream tracked-source checkout for the local simulator."""
from pathlib import Path
import subprocess

SOURCE = "9826b62bc1ef4d00e70339c0d84a083d7e35ec79"


def validate_source(path):
    root = Path(path).resolve()
    try:
        result = subprocess.run(["git", "--no-optional-locks", "-C", str(root),
                                 "rev-parse", "--show-toplevel", "HEAD"],
                                capture_output=True, text=True, check=True, timeout=15)
        lines = result.stdout.splitlines()
        if lines != [str(root), SOURCE]:
            raise ValueError("wrong tau2 source commit or checkout root")
        status = subprocess.run(["git", "--no-optional-locks", "-C", str(root), "status",
                                 "--porcelain", "--untracked-files=no"],
                                capture_output=True, text=True, check=True, timeout=30)
        if status.stdout.strip():
            raise ValueError("pinned tau2 tracked files have local changes")
        if not (root/"src/tau2/domains/telecom/environment.py").is_file():
            raise ValueError("missing tau2 telecom source")
        if not (root/"data/tau2/domains/telecom/tasks.json").is_file():
            raise ValueError("missing tau2 telecom fixtures")
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("unable to verify pinned tau2 checkout") from exc
    return root
