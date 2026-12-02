from pathlib import Path

import pytest

from transcriber.subtitles import (
    confirm_overwrite,
    format_timestamp,
    get_output_path,
    write_subtitles,
)
from transcriber.whisper import TranscriptionSegment


@pytest.mark.parametrize(
    "input_path,expected",
    [
        ("/media/reunion.mp4", "/media/reunion.sub"),
        ("/media/audio.mp3", "/media/audio.sub"),
        ("/media/videos/clase.mp4", "/media/videos/clase.sub"),
    ],
)
def test_output_path(input_path, expected):
    assert get_output_path(input_path) == Path(expected)


@pytest.mark.parametrize(
    "centiseconds,expected",
    [
        (0, "00:00:00.00"),
        (8345, "00:01:23.45"),
        (372345, "01:02:03.45"),
        (1080000, "03:00:00.00"),
    ],
)
def test_timestamp_format(centiseconds, expected):
    assert format_timestamp(centiseconds) == expected


def test_write_subtitles(tmp_path):
    output = tmp_path / "audio.sub"

    segments = [
        TranscriptionSegment(0.0, 2.5, "Hola"),
        TranscriptionSegment(3.0, 5.0, "Buenos días"),
    ]

    count = write_subtitles(output, iter(segments))

    assert count == 2

    assert output.read_text(encoding="utf-8") == (
        "00:00:00.00,00:00:02.50\n"
        "Hola\n\n"
        "00:00:03.00,00:00:05.00\n"
        "Buenos días\n\n"
    )


def test_reject_empty_transcription(tmp_path):
    output = tmp_path / "empty.sub"

    with pytest.raises(ValueError):
        write_subtitles(output, iter([]))

    assert not output.exists()


@pytest.mark.parametrize(
    "segments",
    [
        [TranscriptionSegment(-1, 2, "Inválido")],
        [TranscriptionSegment(3, 2, "Inválido")],
        [
            TranscriptionSegment(0, 3, "Primero"),
            TranscriptionSegment(2, 4, "Segundo"),
        ],
    ],
)
def test_invalid_timestamps(tmp_path, segments):
    output = tmp_path / "invalid.sub"

    with pytest.raises(ValueError):
        write_subtitles(output, iter(segments))

    assert not output.exists()


def test_existing_file(tmp_path):
    output = tmp_path / "existing.sub"
    output.write_text("Original", encoding="utf-8")

    with pytest.raises(FileExistsError):
        write_subtitles(
            output,
            [TranscriptionSegment(0, 2, "Nuevo")],
        )

    assert output.read_text(encoding="utf-8") == "Original"


@pytest.mark.parametrize("answer", ["s", "si", "sí"])
def test_accept_overwrite(tmp_path, monkeypatch, answer):
    output = tmp_path / "existing.sub"
    output.touch()

    monkeypatch.setattr("builtins.input", lambda _: answer)

    assert confirm_overwrite(output) is True


def test_reject_overwrite(tmp_path, monkeypatch):
    output = tmp_path / "existing.sub"
    output.touch()

    monkeypatch.setattr("builtins.input", lambda _: "n")

    with pytest.raises(FileExistsError):
        confirm_overwrite(output)


def test_force_overwrite(tmp_path):
    output = tmp_path / "existing.sub"
    output.write_text("Original", encoding="utf-8")

    overwrite = confirm_overwrite(output, force=True)

    assert overwrite is True

    write_subtitles(
        output,
        [TranscriptionSegment(0, 2, "Nuevo")],
        overwrite=overwrite,
    )

    assert "Nuevo" in output.read_text(encoding="utf-8")


def test_preserve_file_on_error(tmp_path):
    output = tmp_path / "existing.sub"
    output.write_text("Original", encoding="utf-8")

    def broken_transcription():
        yield TranscriptionSegment(0, 2, "Nuevo")
        raise RuntimeError("Error simulado")

    with pytest.raises(RuntimeError):
        write_subtitles(
            output,
            broken_transcription(),
            overwrite=True,
        )

    assert output.read_text(encoding="utf-8") == "Original"
    assert not list(tmp_path.glob("*.tmp"))