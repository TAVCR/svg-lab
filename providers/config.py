"""Provider configuration: ``svg_lab.toml`` plus a few environment variables.

Rules enforced here, so they cannot be broken by a typo elsewhere:

* ``[local]`` must point at this machine only. A "local"
  provider that quietly points at a public host would defeat the privacy promise.
* API keys are never read from the file, only from the environment variable named
  by ``api_key_env``.
* Cloud use is a master switch (``[cloud] enabled`` or ``SVG_LAB_CLOUD=off``).
"""

from __future__ import annotations

import ipaddress
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlsplit

from .base import ConfigError

try:  # Python 3.11+
    import tomllib as _toml
except ImportError:  # pragma: no cover - Python 3.10
    try:
        import tomli as _toml  # type: ignore[no-redef]
    except ImportError:
        _toml = None  # type: ignore[assignment]

KINDS = {"openai-compat", "anthropic", "gemini"}
JSON_MODES = {"none", "object", "schema"}
JUDGE_PREFER = {"auto", "local", "cloud"}
LOCAL_NAMES = {"localhost"}
DEFAULT_BASES = {
    "anthropic": "https://api.anthropic.com",
    "gemini": "https://generativelanguage.googleapis.com",
    "openai-compat": "https://api.openai.com/v1",
}


@dataclass(frozen=True)
class ProviderSpec:
    name: str
    kind: str
    model: str
    base_url: str
    is_cloud: bool
    api_key_env: str | None = None
    timeout: float = 600.0
    max_image_side: int = 1600
    token_param: str = "max_tokens"
    json_mode: str = "none"
    send_temperature: bool = True
    extra_body: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Config:
    local: ProviderSpec | None = None
    cloud: dict[str, ProviderSpec] = field(default_factory=dict)
    cloud_enabled: bool = True
    cloud_judge: str | None = None
    judge_prefer: str = "auto"
    temperature: float = 0.2
    seed: int | None = None
    source: str = "defaults"
    persistent: bool = False


def is_local_host(host: str | None) -> bool:
    """True for loopback addresses only."""
    if not host:
        return False
    host = host.strip("[]").lower()
    if host in LOCAL_NAMES:
        return True
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    return address.is_loopback


def _spec(name: str, table: Mapping[str, Any], *, cloud: bool) -> ProviderSpec:
    if "api_key" in table:
        raise ConfigError(
            f"[{'cloud.' if cloud else ''}{name}] contiene 'api_key'. No guardes claves en el archivo: "
            "usa api_key_env con el nombre de una variable de entorno."
        )
    kind = str(table.get("kind", "openai-compat"))
    if kind not in KINDS:
        raise ConfigError(
            f"[{name}] kind='{kind}' no es válido. Usa: {', '.join(sorted(KINDS))}."
        )
    model = str(table.get("model", "")).strip()
    if not model or model.startswith("REEMPLAZA"):
        raise ConfigError(
            f"[{name}] necesita 'model' con el identificador real del modelo."
        )
    base_url = str(table.get("url") or DEFAULT_BASES.get(kind, "")).rstrip("/")
    if not base_url.startswith(("http://", "https://")):
        raise ConfigError(f"[{name}] url debe empezar por http:// o https://.")
    host = urlsplit(base_url).hostname
    parsed = urlsplit(base_url)
    if (
        parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or not host
    ):
        raise ConfigError("URL inválida. Usa api_key_env para la autenticación.")
    if not cloud and (kind != "openai-compat" or not table.get("url")):
        raise ConfigError("Local requiere una URL compatible con OpenAI.")
    if cloud:
        if urlsplit(base_url).scheme != "https" and not is_local_host(host):
            raise ConfigError(f"[cloud.{name}] debe usar https.")
    elif not is_local_host(host):
        raise ConfigError(
            f"[local] url apunta a '{host}', que no es una dirección de este equipo. "
            "Si es un servicio remoto, configúralo en [cloud.*] para que exija consentimiento."
        )
    json_mode = str(table.get("json_mode", "none"))
    if json_mode not in JSON_MODES:
        raise ConfigError(f"[{name}] json_mode debe ser uno de {sorted(JSON_MODES)}.")
    extra = table.get("extra_body", {})
    if not isinstance(extra, dict):
        raise ConfigError(f"[{name}] extra_body debe ser una tabla.")
    if (
        not 1 <= float(table.get("timeout", 240)) <= 1800
        or not 16 <= int(table.get("max_image_side", 1600)) <= 8192
    ):
        raise ConfigError("timeout o max_image_side fuera de rango.")
    return ProviderSpec(
        name=name,
        kind=kind,
        model=model,
        base_url=base_url,
        is_cloud=cloud,
        api_key_env=(str(table["api_key_env"]) if table.get("api_key_env") else None),
        timeout=float(table.get("timeout", 600 if not cloud else 240)),
        max_image_side=int(table.get("max_image_side", 2048 if cloud else 1600)),
        token_param=str(table.get("token_param", "max_tokens")),
        json_mode=json_mode,
        send_temperature=bool(table.get("send_temperature", True)),
        extra_body=dict(extra),
    )


def _truthy_off(value: str | None) -> bool:
    return value is not None and value.strip().lower() in {
        "off",
        "0",
        "false",
        "no",
        "disabled",
    }


def load_config(
    path: Path | str | None = None,
    env: Mapping[str, str] | None = None,
    app_root: Path | None = None,
) -> Config:
    """Load settings. Missing file is fine: everything then comes from the environment."""
    env = os.environ if env is None else env
    app_root = app_root or Path(__file__).resolve().parent.parent
    chosen = path or env.get("SVG_LAB_CONFIG") or (app_root / "svg_lab.toml")
    chosen = Path(chosen)
    data: dict[str, Any] = {}
    source = "env"
    if chosen.is_file():
        if _toml is None:
            raise ConfigError(
                "Leer svg_lab.toml requiere Python 3.11+ o el paquete 'tomli'."
            )
        try:
            data = _toml.loads(chosen.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ConfigError(f"No se pudo leer {chosen.name}: {exc}") from exc
        source = str(chosen)
    elif path or env.get("SVG_LAB_CONFIG"):
        raise ConfigError(f"No existe el archivo de configuración: {chosen}")

    local = None
    local_table = data.get("local")
    if isinstance(local_table, dict) and local_table:
        local = _spec("local", local_table, cloud=False)
    elif env.get("SVG_LAB_LOCAL_VLM_URL"):
        local = _spec(
            "local",
            {
                "url": env["SVG_LAB_LOCAL_VLM_URL"],
                "model": env.get("SVG_LAB_LOCAL_VLM_MODEL", "local"),
                "extra_body": {"chat_template_kwargs": {"enable_thinking": False}},
            },
            cloud=False,
        )

    cloud_table = data.get("cloud", {})
    if not isinstance(cloud_table, dict):
        raise ConfigError("[cloud] debe ser una tabla.")
    providers: dict[str, ProviderSpec] = {}
    for name, table in cloud_table.items():
        if isinstance(table, dict):
            providers[name] = _spec(name, table, cloud=True)
    enabled = cloud_table.get("enabled", True)
    if type(enabled) is not bool:
        raise ConfigError("cloud.enabled debe ser true o false")
    if _truthy_off(env.get("SVG_LAB_CLOUD")):
        enabled = False
    judge_table = (
        data.get("judge", {}) if isinstance(data.get("judge", {}), dict) else {}
    )
    prefer = str(judge_table.get("prefer", env.get("SVG_LAB_JUDGE", "auto")))
    if prefer not in JUDGE_PREFER:
        raise ConfigError(f"[judge] prefer debe ser uno de {sorted(JUDGE_PREFER)}.")
    cloud_judge = judge_table.get("cloud")
    if cloud_judge and cloud_judge not in providers:
        raise ConfigError(
            f"El juez en la nube '{cloud_judge}' no está definido en [cloud.{cloud_judge}]."
        )
    sampling = (
        data.get("sampling", {}) if isinstance(data.get("sampling", {}), dict) else {}
    )
    seed = sampling.get("seed")
    return Config(
        local=local,
        cloud=providers,
        cloud_enabled=enabled,
        cloud_judge=str(cloud_judge) if cloud_judge else None,
        judge_prefer=prefer,
        temperature=float(sampling.get("temperature", 0.2)),
        seed=int(seed) if seed is not None else None,
        source=source,
        persistent=data.get("runtime", {}).get("persistent", False) is True
        or env.get("SVG_LAB_PERSISTENT") == "1",
    )
