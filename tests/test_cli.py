import pytest

from transcriber.cli import (
    build_configs,
    build_parser,
    validate_input,
)


@pytest.mark.parametrize("extension", [".mp3", ".mp4", ".MP3"])
def test_supported_extensions(tmp_path, extension):
    file = tmp_path / f"audio{extension}"
    file.touch()

    validate_input(file)


def test_unsupported_extension(tmp_path):
    file = tmp_path / "audio.wav"
    file.touch()

    with pytest.raises(ValueError):
        validate_input(file)


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        validate_input(tmp_path / "missing.mp3")


def test_cli_arguments_override_environment(monkeypatch):
    monkeypatch.setenv("WHISPER_LANGUAGE", "es")

    parser = build_parser()

    args = parser.parse_args([
        "audio.mp3",
        "--language", "en",
        "--chunk-seconds", "30",
        "--overlap-seconds", "2",
    ])

    whisper_config, audio_config = build_configs(args)

    assert whisper_config.language == "en"
    assert audio_config.chunk_seconds == 30
    assert audio_config.overlap_seconds == 2


def test_invalid_chunk_configuration():
    parser = build_parser()

    args = parser.parse_args([
        "audio.mp3",
        "--chunk-seconds", "10",
        "--overlap-seconds", "15",
    ])

    with pytest.raises(ValueError):
        build_configs(args)