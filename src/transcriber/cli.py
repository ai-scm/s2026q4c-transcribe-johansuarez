import argparse
import shutil
import sys
import time
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from typing import Iterable, Iterator

from transcriber.config import AudioConfig, WhisperConfig
from transcriber.pipeline import TranscriptionPipeline
from transcriber.subtitles import (
    confirm_overwrite,
    get_output_path,
    write_subtitles,
)
from transcriber.whisper import (
    TranscriptionSegment,
    WhisperTranscriber,
)


SUPPORTED_EXTENSIONS = {".mp3", ".mp4"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="transcribir",
        description=(
            "Servicio local de transcripción "
            "de audio y video con Whisper"
        ),
    )

    parser.add_argument(
        "input_path",
        type=Path,
        help="Ruta del archivo MP3 o MP4",
    )

    parser.add_argument(
        "--language",
        help="Idioma de transcripción, por ejemplo es o en",
    )

    parser.add_argument(
        "--model",
        help="Modelo de Whisper",
    )

    parser.add_argument(
        "--device",
        choices=["cpu", "cuda"],
        help="Dispositivo de procesamiento",
    )

    parser.add_argument(
        "--compute-type",
        help="Tipo de cálculo del modelo",
    )

    parser.add_argument(
        "--beam-size",
        type=int,
        help="Tamaño del beam search",
    )

    parser.add_argument(
        "--chunk-seconds",
        type=int,
        help="Duración de los bloques de audio",
    )

    parser.add_argument(
        "--overlap-seconds",
        type=int,
        help="Solapamiento entre bloques",
    )

    parser.add_argument(
        "--force",
        action="store_true",
        help="Sobrescribir sin solicitar confirmación",
    )

    return parser


def validate_input(input_path: Path) -> None:
    if not input_path.is_file():
        raise FileNotFoundError(
            f"El archivo no existe: {input_path}"
        )

    if input_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            "Formato no soportado. Utiliza MP3 o MP4."
        )


def build_configs(
    args: argparse.Namespace,
) -> tuple[WhisperConfig, AudioConfig]:

    whisper_config = WhisperConfig.from_env()
    audio_config = AudioConfig.from_env()

    whisper_fields = (
        "model",
        "device",
        "compute_type",
        "language",
        "beam_size",
    )

    audio_fields = (
        "chunk_seconds",
        "overlap_seconds",
    )

    whisper_overrides = {
        field: getattr(args, field)
        for field in whisper_fields
        if getattr(args, field) is not None
    }

    audio_overrides = {
        field: getattr(args, field)
        for field in audio_fields
        if getattr(args, field) is not None
    }

    whisper_config = replace(
        whisper_config,
        **whisper_overrides,
    )

    audio_config = replace(
        audio_config,
        **audio_overrides,
    )

    if whisper_config.beam_size <= 0:
        raise ValueError("Beam size debe ser positivo")

    if audio_config.chunk_seconds <= 0:
        raise ValueError(
            "La duración del bloque debe ser positiva"
        )

    if not (
        0 <= audio_config.overlap_seconds
        < audio_config.chunk_seconds
    ):
        raise ValueError("Solapamiento inválido")

    return whisper_config, audio_config


def report_progress(
    segments: Iterable[TranscriptionSegment],
) -> Iterator[TranscriptionSegment]:

    last_report = time.monotonic()

    for segment in segments:
        now = time.monotonic()

        if now - last_report >= 15:
            print(
                f"Transcripción hasta: "
                f"{segment.end:.2f} segundos",
                flush=True,
            )

            last_report = now

        yield segment


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        input_path = args.input_path

        validate_input(input_path)

        output_path = get_output_path(input_path)

        overwrite = confirm_overwrite(
            output_path,
            force=args.force,
        )

        whisper_config, audio_config = build_configs(args)

        if shutil.which("ffmpeg") is None:
            raise RuntimeError("FFmpeg no está disponible")

        print("Iniciando transcripción local")
        print(f"Entrada: {input_path}")
        print(f"Salida: {output_path}")
        print(f"Modelo: {whisper_config.model}")
        print(f"Idioma: {whisper_config.language}")
        print(f"Dispositivo: {whisper_config.device}")
        print(f"Cálculo: {whisper_config.compute_type}")
        print(f"Bloques: {audio_config.chunk_seconds}s")

        start_time = time.monotonic()

        print("Cargando modelo Whisper...", flush=True)

        transcriber = WhisperTranscriber(whisper_config)

        pipeline = TranscriptionPipeline(
            transcriber=transcriber,
            audio_config=audio_config,
        )

        print("Procesando audio...", flush=True)

        with closing(
            pipeline.transcribe(input_path)
        ) as segments:

            count = write_subtitles(
                output_path,
                report_progress(segments),
                overwrite=overwrite,
            )

        elapsed = time.monotonic() - start_time

        print("\nTranscripción completada")
        print(f"Archivo generado: {output_path}")
        print(f"Segmentos: {count}")
        print(f"Tiempo de ejecución: {elapsed:.2f}s")

        return 0

    except KeyboardInterrupt:
        print(
            "\nTranscripción interrumpida",
            file=sys.stderr,
        )
        return 130

    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())