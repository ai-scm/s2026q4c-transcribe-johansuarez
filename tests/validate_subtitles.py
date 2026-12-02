import math
import re
import subprocess
import sys
from pathlib import Path


def parse_timestamp(value):
    match = re.fullmatch(
        r"(\d{2,}):([0-5]\d):([0-5]\d)\.(\d{2})",
        value,
    )

    if match is None:
        raise ValueError(f"Invalid timestamp: {value}")

    hours, minutes, seconds, fraction = map(
        int, match.groups()
    )

    return (
        hours * 360000
        + minutes * 6000
        + seconds * 100
        + fraction
    )


def validate(input_path):
    input_path = Path(input_path)
    output_path = input_path.with_suffix(".sub")

    assert input_path.is_file(), "Input file missing"
    assert output_path.is_file(), "Subtitle file missing"
    assert output_path.stat().st_size > 0, "Empty file"

    duration = float(
        subprocess.check_output(
            [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(input_path),
            ],
            text=True,
        ).strip()
    )

    assert math.isfinite(duration) and duration > 0

    previous_end = 0
    count = 0

    with output_path.open(encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            start, end = map(
                parse_timestamp,
                line.strip().split(","),
            )

            text = file.readline().strip()
            separator = file.readline()

            assert start >= previous_end, "Unordered timestamps"
            assert end > start, "Invalid duration"
            assert text, "Empty subtitle"
            assert not separator.strip(), "Invalid separator"

            previous_end = end
            count += 1

    assert count > 0, "No subtitles generated"
    assert previous_end / 100 <= duration + 1

    print(f"Input: {input_path}")
    print(f"Output: {output_path}")
    print(f"Media duration: {duration:.2f}s")
    print(f"Segments: {count}")
    print(f"Last timestamp: {previous_end / 100:.2f}s")
    print("VALIDATION PASSED")


if __name__ == "__main__":
    for path in sys.argv[1:]:
        validate(path)