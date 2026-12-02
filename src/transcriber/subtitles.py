import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Iterable

from transcriber.whisper import TranscriptionSegment


def get_output_path(input_path: str | Path) -> Path:
    return Path(input_path).with_suffix(".sub")


def format_timestamp(centiseconds: int) -> str:
    hours, remainder = divmod(centiseconds, 360000)
    minutes, remainder = divmod(remainder, 6000)
    seconds, fraction = divmod(remainder, 100)

    return (
        f"{hours:02d}:{minutes:02d}:"
        f"{seconds:02d}.{fraction:02d}"
    )


def write_subtitles(
    output_path: str | Path,
    segments: Iterable[TranscriptionSegment],
    *,
    overwrite: bool = False,
) -> int:

    output_path = Path(output_path)

    if output_path.exists() and not overwrite:
        raise FileExistsError(
            f"El archivo ya existe: {output_path}"
        )

    temp_path = None
    count = 0
    previous_end = 0

    try:
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=output_path.parent,
            prefix=f".{output_path.name}.",
            suffix=".tmp",
            delete=False,
        ) as file:

            temp_path = Path(file.name)

            for segment in segments:
                text = " ".join(segment.text.split())

                if not text:
                    continue

                if (
                    not math.isfinite(segment.start)
                    or not math.isfinite(segment.end)
                    or segment.start < 0
                    or segment.end <= segment.start
                ):
                    raise ValueError("Timestamp inválido")

                start = round(segment.start * 100)
                end = round(segment.end * 100)

                if end <= start:
                    continue

                if start < previous_end:
                    raise ValueError(
                        "Los timestamps no están ordenados"
                    )

                file.write(
                    f"{format_timestamp(start)},"
                    f"{format_timestamp(end)}\n"
                    f"{text}\n\n"
                )

                previous_end = end
                count += 1

        if count == 0:
            raise ValueError(
                "No se generaron segmentos de transcripción"
            )

        if output_path.exists() and not overwrite:
            raise FileExistsError(
                f"El archivo ya existe: {output_path}"
            )

        os.replace(temp_path, output_path)

        return count

    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)

def confirm_overwrite(
    output_path: str | Path,
    *,
    force: bool = False,
) -> bool:

    output_path = Path(output_path)

    if force:
        return True

    if not output_path.exists():
        return False

    print(f"El archivo ya existe: {output_path}")

    try:
        answer = input(
            "¿Deseas sobrescribirlo? [s/N]: "
        ).strip().lower()

    except EOFError:
        answer = ""

    if answer in {"s", "si", "sí"}:
        return True

    raise FileExistsError(
        "Operación cancelada. El archivo no se modificó."
    )