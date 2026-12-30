"""Make a self-contained, symlink-free skill ZIP for offline use."""
from __future__ import annotations

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skill" / "lite-3d-pattern-checker"


def files(folder):
    # Path.rglob does not descend into the linked runtime on Python 3.9.
    for p in sorted(folder.iterdir()):
        if p.name.startswith(".") or p.name == "__pycache__" or p.suffix in (".pyc", ".pyo"):
            continue
        if p.is_dir():
            yield from files(p)
        else:
            yield p


def package(out, agent_only=False):
    out.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(out, "w", compression=ZIP_DEFLATED) as archive:
        if agent_only:
            instructions = (SKILL / "SKILL.md").read_text().split("## Optional previews")[0]
            archive.writestr(SKILL.name + "/SKILL.md", instructions.strip() + "\n")
            scripts = SKILL.name + "/scripts/"
            archive.writestr(scripts + "lite_pattern_checker.py",
                             "from check_garment.cli import main\nraise SystemExit(main())\n")
            runtime = PROJECT / "src/check_garment"
            modules = ("__init__", "cli", "measurement", "physics_5mm", "importers", "geometry", "cloth", "renderer")
            for name in [n + ".py" for n in modules] + ["assets/cloth_xpbd_5mm.wasm", "assets/libcheck_garment_fast.dylib"]:
                archive.write(runtime / name, scripts + "check_garment/" + name)
        else:
            for path in files(SKILL):
                archive.write(path.resolve(), path.relative_to(SKILL.parent))
        archive.write(PROJECT/"LICENSE", SKILL.name+"/LICENSE")
    print(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--agent-only", action="store_true", help="Package the two measurement commands only")
    args = parser.parse_args()
    if args.out.suffix != ".zip" or SKILL in args.out.resolve().parents:
        parser.error("Choose a .zip destination outside of the skill directory")
    package(args.out, args.agent_only)
