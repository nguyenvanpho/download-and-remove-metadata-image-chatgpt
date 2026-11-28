---
name: remove-image-metadata
description: "Remove EXIF, GPS, XMP, IPTC, PNG text, and embedded provenance metadata from user-provided image files. Use for one image or a batch, including Vietnamese requests such as xoá metadata ảnh. Return cleaned image files, optionally as a ZIP."
---

# Remove image metadata

Follow the user's explicit instructions over defaults in this skill.

Use the packaged [Python script](scripts/clean_images.py) to rebuild an image
from its decoded pixels. This workflow requires Python 3.9+, Pillow, a code
execution tool, and access to the input files. It works without a remote server.

1. Resolve only the files the user supplied or selected for this request. If
   none are accessible, ask which images to process. Do not scan unrelated
   folders or infer that every image in the conversation is authorized.
2. Locate `scripts/clean_images.py` relative to this skill. Use the available
   Python runtime. If Pillow is missing, install the plugin's [requirements](../../requirements.txt)
   in the execution environment using the host's normal dependency workflow.
   If execution or installation is unavailable, explain what is missing;
   do not claim to have processed an image.
3. Choose a writable output directory separate from the input files. Default
   to PNG, which avoids another lossy compression pass. Use `--format preserve`,
   `jpeg`, or `webp` when requested. JPEG and WebP are re-encoded and can change
   pixel values. Keep the original dimensions unless a resize is requested.
4. Run the script with explicit input paths and `--output-dir`. For example,
   replacing the sample paths with the actual accessible file paths:

   ```sh
   python "<skill directory>/scripts/clean_images.py" "/path/input.png" "/path/photo.jpg" --output-dir "/path/cleaned" --zip "/path/cleaned-images.zip"
   ```

   Add `--zip` for multiple images unless the user wants individual files only.
   Optional flags are `--quality 95`, `--max-size 2048`, `--background '#ffffff'`,
   and `--keep-icc`. Use `--keep-icc` only when requested: the color profile is
   metadata, and it is removed by default.
5. Read the JSON report from stdout and check the exit status. A nonzero status
   can include successful images as well as per-file errors. Return available
   successes and identify failures. Animated images and multipage files are
   rejected rather than silently reduced to one frame.
6. Link the actual output images and ZIP using the host's supported file-link
   format. Briefly state how many images succeeded and the output format. Do
   not expose EXIF/GPS values in the reply. Do not invent output links.

The script uses new filenames and leaves inputs intact. It applies EXIF
orientation before stripping metadata. `preserve` retains PNG/JPEG/WebP;
other supported static formats are exported as PNG.

Describe the result as removal of embedded image metadata. The script does
not remove visible or pixel-embedded watermarks, and does not establish that
an image is human-made. Discuss that distinction when relevant to the request.
