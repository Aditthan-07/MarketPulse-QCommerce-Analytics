"""Execute all MarketPulse research notebooks headlessly and persist outputs."""

from __future__ import annotations

from pathlib import Path

import nbformat
from nbclient import NotebookClient

from src.config import NOTEBOOKS_DIR, ROOT_DIR


def execute_all_notebooks(notebooks_dir: Path = NOTEBOOKS_DIR) -> list[Path]:
    """Run every .ipynb notebook in sorted order and save executed cell outputs."""
    executed: list[Path] = []
    for nb_path in sorted(notebooks_dir.glob("*.ipynb")):
        nb = nbformat.read(nb_path, as_version=4)
        client = NotebookClient(
            nb,
            timeout=180,
            kernel_name="python3",
            resources={"metadata": {"path": str(ROOT_DIR)}},
        )
        client.execute()
        nbformat.write(nb, nb_path)
        executed.append(nb_path)
        print(f"Executed: {nb_path.name}")
    return executed


if __name__ == "__main__":
    execute_all_notebooks()
