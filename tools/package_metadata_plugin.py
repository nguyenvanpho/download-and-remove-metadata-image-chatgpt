"""Build a standalone plugin archive without desktop binaries or dependencies."""

import argparse
import json
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "pdz-image-metadata"


def build_archive(output_dir):
    manifest = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    if manifest["name"] != PLUGIN.name:
        raise ValueError("Plugin directory and manifest name must match.")
    if manifest["$schema"] != "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json":
        raise ValueError("The portable plugin schema is missing.")
    interface = manifest["extensions"]["com.openai"]["interface"]
    if not 1 <= len(interface["shortDescription"]) <= 30:
        raise ValueError("Plugin subtitle must contain 1 to 30 characters.")
    required = ["plugin.json", "README.md", "LICENSE", "requirements.txt",
                "skills/remove-image-metadata/SKILL.md",
                "skills/remove-image-metadata/scripts/clean_images.py"]
    for relative in required:
        if not (PLUGIN / relative).is_file() or (PLUGIN / relative).is_symlink():
            raise ValueError(f"Missing or nonportable plugin file: {relative}")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / f"{manifest['name']}-v{manifest['version']}.zip"
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for relative in required:
            info = zipfile.ZipInfo(f"{manifest['name']}/{relative}", (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (PLUGIN / relative).read_bytes())
    with zipfile.ZipFile(destination) as archive:
        expected = {f"{manifest['name']}/{relative}" for relative in required}
        if set(archive.namelist()) != expected or archive.testzip() is not None:
            raise ValueError("Plugin archive failed verification.")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "release")
    print(build_archive(parser.parse_args().output_dir))
