import os
from dataclasses import dataclass


@dataclass(frozen=True)
class WhisperConfig:
    model: str = "small"
    device: str = "cpu"
    compute_type: str = "int8"
    language: str = "es"
    beam_size: int = 5
    model_dir: str = "/models"
    local_files_only: bool = True

    @classmethod
    def from_env(cls) -> "WhisperConfig":
        return cls(
            model=os.getenv("WHISPER_MODEL", "small"),
            device=os.getenv("WHISPER_DEVICE", "cpu"),
            compute_type=os.getenv("WHISPER_COMPUTE_TYPE", "int8"),
            language=os.getenv("WHISPER_LANGUAGE", "es"),
            beam_size=int(os.getenv("WHISPER_BEAM_SIZE", "5")),
            model_dir=os.getenv("WHISPER_MODEL_DIR", "/models"),
            local_files_only=os.getenv(
                "WHISPER_LOCAL_FILES_ONLY", "true"
            ).lower() == "true",
        )

@dataclass(frozen=True)
class AudioConfig:
    chunk_seconds: int = 60
    overlap_seconds: int = 2

    @classmethod
    def from_env(cls) -> "AudioConfig":
        return cls(
            chunk_seconds=int(
                os.getenv("AUDIO_CHUNK_SECONDS", "60")
            ),
            overlap_seconds=int(
                os.getenv("AUDIO_OVERLAP_SECONDS", "2")
            ),
        )