"""Strip image metadata by saving a fresh image made only from decoded pixels."""

import argparse
import json
import re
import sys
import warnings
import zipfile
from pathlib import Path

from PIL import Image, ImageOps


MAX_INPUT_BYTES = 100 * 1024 * 1024
MAX_PIXELS = 50_000_000
OUTPUT_FORMATS = {"png": ("PNG", ".png"), "jpeg": ("JPEG", ".jpg"), "webp": ("WEBP", ".webp")}


def clean_image(source, output_dir, *, output_format="png", quality=95,
                max_size=None, keep_icc=False, background="#ffffff"):
    """Create a cleaned copy and return its path and basic, non-sensitive facts."""
    source = Path(source)
    output_dir = Path(output_dir)
    if output_format not in (*OUTPUT_FORMATS, "preserve"):
        raise ValueError("Output format must be png, jpeg, webp, or preserve.")
    if not 1 <= quality <= 100:
        raise ValueError("Quality must be between 1 and 100.")
    if max_size is not None and max_size < 1:
        raise ValueError("Maximum size must be a positive integer.")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", background):
        raise ValueError("Background must be a six-digit hex color, such as #ffffff.")
    if not source.is_file():
        raise ValueError("Input must be an existing image file.")
    if source.stat().st_size > MAX_INPUT_BYTES:
        raise ValueError("Input exceeds the 100 MiB file limit.")

    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(source) as image:
            source_format = image.format
            if image.width * image.height > MAX_PIXELS:
                raise ValueError("Input exceeds the 50 megapixel limit.")
            if getattr(image, "n_frames", 1) != 1:
                raise ValueError("Animated images and multipage images are not supported.")
            image.load()
            icc = image.info.get("icc_profile") if keep_icc else None
            image = ImageOps.exif_transpose(image)
            chosen_format = output_format
            if chosen_format == "preserve":
                chosen_format = {"PNG": "png", "JPEG": "jpeg", "WEBP": "webp"}.get(source_format, "png")
            file_format, extension = OUTPUT_FORMATS[chosen_format]
            has_alpha = "A" in image.getbands() or (
                image.mode == "P" and "transparency" in image.info
            )
            if chosen_format == "jpeg":
                if has_alpha:
                    rgba = image.convert("RGBA")
                    color = tuple(int(background[i:i + 2], 16) for i in (1, 3, 5))
                    image = Image.new("RGB", rgba.size, color)
                    image.paste(rgba, mask=rgba.getchannel("A"))
                else:
                    image = image.convert("RGB")
            elif image.mode not in ("RGB", "RGBA", "L", "LA"):
                image = image.convert("RGBA" if has_alpha else "RGB")
            if max_size is not None:
                image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            clean = Image.frombytes(image.mode, image.size, image.tobytes())

    save_options = {"icc_profile": icc} if icc else {}
    if chosen_format == "jpeg":
        save_options.update(quality=quality, optimize=True, progressive=True,
                            subsampling=0 if quality >= 90 else 2)
    elif chosen_format == "webp":
        save_options.update(quality=quality, method=6)
    else:
        save_options["optimize"] = True

    output_dir.mkdir(parents=True, exist_ok=True)
    stem = source.stem + "_clean"
    suffix = 0
    while True:
        name = stem + (f"_{suffix}" if suffix else "") + extension
        destination = output_dir / name
        try:
            output = destination.open("xb")
            break
        except FileExistsError:
            suffix += 1
    try:
        with output:
            clean.save(output, file_format, **save_options)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    finally:
        clean.close()

    return {
        "input": str(source.resolve()),
        "output": str(destination.resolve()),
        "format": file_format,
        "width": clean.width,
        "height": clean.height,
        "bytes": destination.stat().st_size,
        "icc_preserved": bool(icc),
    }


def create_zip(results, destination):
    """Archive only successful outputs, without overwriting any existing file."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    archive = zipfile.ZipFile(destination, "x", compression=zipfile.ZIP_DEFLATED)
    try:
        with archive:
            for result in results:
                path = Path(result["output"])
                archive.write(path, arcname=path.name)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    return str(destination.resolve())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="+", type=Path, help="Explicit input image paths")
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--format", dest="output_format", default="png",
                        choices=[*OUTPUT_FORMATS, "preserve"])
    parser.add_argument("--quality", type=int, default=95)
    parser.add_argument("--max-size", type=int)
    parser.add_argument("--background", default="#ffffff")
    parser.add_argument("--keep-icc", action="store_true")
    parser.add_argument("--zip", dest="zip_path", type=Path)
    args = parser.parse_args(argv)

    report = {"succeeded": 0, "failed": 0, "files": [], "errors": [], "zip": None}
    options = {key: getattr(args, key) for key in (
        "output_format", "quality", "max_size", "keep_icc", "background"
    )}
    for source in args.images:
        try:
            report["files"].append(clean_image(source, args.output_dir, **options))
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError,
                Image.DecompressionBombWarning) as error:
            report["errors"].append({"input": str(source), "error": str(error)})
    report["succeeded"] = len(report["files"])
    report["failed"] = len(report["errors"])
    archive_failed = False
    if args.zip_path and report["files"]:
        try:
            report["zip"] = create_zip(report["files"], args.zip_path)
        except (OSError, ValueError, zipfile.BadZipFile) as error:
            report["errors"].append({"archive": str(args.zip_path), "error": str(error)})
            archive_failed = True
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 1 if report["failed"] or archive_failed else 0


if __name__ == "__main__":
    sys.exit(main())
