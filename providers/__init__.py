"""Vision-model providers (local and cloud) behind one interface."""

from . import audit
from .base import (
    CloudNotAllowed,
    ConfigError,
    NoJudgeAvailable,
    ProviderError,
    VisionLLM,
    encode_image,
)
from .config import Config, ProviderSpec, is_local_host, load_config
from .registry import (
    JudgeChoice,
    cloud_provider,
    describe,
    local_provider,
    make_provider,
    resolve_judge,
)

__all__ = [
    "audit",
    "CloudNotAllowed",
    "Config",
    "ConfigError",
    "JudgeChoice",
    "NoJudgeAvailable",
    "ProviderError",
    "ProviderSpec",
    "VisionLLM",
    "cloud_provider",
    "describe",
    "encode_image",
    "is_local_host",
    "load_config",
    "local_provider",
    "make_provider",
    "resolve_judge",
]
