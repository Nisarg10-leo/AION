"""Build a clean, self-contained `final` project folder and submission ZIP."""
from __future__ import annotations

import hashlib
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "final"
PROJECT_DIRS = (
    "app", "data", "docs", "eval", "graph", "integration", "ontology",
    "phase1", "phase2", "phase3", "schemas", "scripts", "tests", "veritas_graph",
)
ROOT_FILES = (
    ".gitignore", ".env.example", "README.md", "requirements.txt", "compose.yaml",
    "TEAM_INTEGRATION.md", "graph_schema.md", "indexing_optimization.md",
    "queries.cypher", "temporal_provenance.md", "AION_VERITAS_GRAPH_INFRASTRUCTURE.zip",
    "AION_VERITAS_GRAPH_INFRASTRUCTURE.zip.sha256",
)
SUBMISSION_PATHS = (
    "app", "phase1", "phase2", "phase3", "ontology", "eval",
    "graph/schema.cypher", "graph/queries.cypher", "graph/load_neo4j.py",
    "scripts/start.ps1", "scripts/stop.ps1", "scripts/reset_local_neo4j_password.ps1",
    "README.md", "requirements.txt", ".env.example", "docs/DEMO_VIDEO_SCRIPT.md", "compose.yaml",
)
EXCLUDED_PARTS = {".git", ".venv", "__pycache__", ".pytest_cache", "node_modules", "final"}


def is_relevant(path: Path) -> bool:
    relative = path.relative_to(ROOT)
    return ".env" not in relative.parts and not any(part in EXCLUDED_PARTS for part in relative.parts)


def build_submission() -> None:
    archive = ROOT / "AION_VERITAS_SUBMISSION.zip"
    files: set[Path] = set()
    for item in SUBMISSION_PATHS:
        source = ROOT / item
        if source.is_dir():
            files.update(p for p in source.rglob("*") if p.is_file() and is_relevant(p))
        elif source.is_file():
            files.add(source)
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for path in sorted(files):
            bundle.write(path, path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(archive) as bundle:
        if bundle.testzip() is not None:
            raise RuntimeError("Submission ZIP integrity check failed.")
        if any(Path(name).name == ".env" for name in bundle.namelist()):
            raise RuntimeError("Refusing to package local .env credentials.")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (ROOT / f"{archive.name}.sha256").write_text(f"{digest}  {archive.name}\n", encoding="ascii")


def assemble() -> None:
    if DEST.exists():
        raise FileExistsError(f"Refusing to overwrite existing folder: {DEST}")
    build_submission()
    DEST.mkdir()
    for directory in PROJECT_DIRS:
        source = ROOT / directory
        if not source.is_dir():
            continue
        for path in source.rglob("*"):
            if not path.is_file() or not is_relevant(path):
                continue
            target = DEST / path.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
    for filename in ROOT_FILES + ("AION_VERITAS_SUBMISSION.zip", "AION_VERITAS_SUBMISSION.zip.sha256"):
        source = ROOT / filename
        if source.is_file():
            shutil.copy2(source, DEST / filename)
    print(f"Created {DEST} with project sources, docs, and current archives.")


if __name__ == "__main__":
    assemble()
