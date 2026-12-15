"""Build providers from a ``Config`` and decide which one may act as judge."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit

from .anthropic import Anthropic
from .base import CloudNotAllowed, NoJudgeAvailable, VisionLLM
from .config import Config, ProviderSpec
from .gemini import Gemini
from .openai_compat import OpenAICompatible

_KINDS = {"openai-compat": OpenAICompatible, "anthropic": Anthropic, "gemini": Gemini}

CLOUD_DISABLED = "Los servicios en la nube están desactivados en la configuración."
CLOUD_NEEDS_CONSENT = "Esta operación enviaría imágenes a un servicio en la nube. Confirma el envío para continuar."


def make_provider(spec: ProviderSpec) -> VisionLLM:
    return _KINDS[spec.kind](spec)


def local_provider(cfg: Config) -> VisionLLM | None:
    return make_provider(cfg.local) if cfg.local else None


def cloud_provider(cfg: Config, name: str, *, consent: bool) -> VisionLLM:
    """Return a cloud provider, or raise ``CloudNotAllowed``.

    This is the single gate for cloud calls made through providers: nothing
    else constructs a cloud provider for use.
    """
    if not cfg.cloud_enabled:
        raise CloudNotAllowed(CLOUD_DISABLED)
    if not consent:
        raise CloudNotAllowed(CLOUD_NEEDS_CONSENT)
    spec = cfg.cloud.get(name)
    if spec is None:
        raise NoJudgeAvailable(f"El proveedor en la nube '{name}' no está configurado.")
    return make_provider(spec)


@dataclass(frozen=True)
class JudgeChoice:
    kind: str  # "local" | "cloud" | "codex-cli"
    label: str
    provider: VisionLLM | None = None

    @property
    def is_cloud(self) -> bool:
        return self.kind != "local"


def _cloud_route(cfg: Config, consent: bool, codex_available: bool) -> JudgeChoice:
    if not cfg.cloud_enabled:
        raise CloudNotAllowed(CLOUD_DISABLED)
    if not consent:
        raise CloudNotAllowed(CLOUD_NEEDS_CONSENT)
    names = [cfg.cloud_judge] if cfg.cloud_judge else list(cfg.cloud)
    for name in names:
        provider = make_provider(cfg.cloud[name])
        if provider.ready():
            return JudgeChoice("cloud", f"{provider.name} · {provider.model}", provider)
    if codex_available:
        return JudgeChoice("codex-cli", "Codex CLI")
    raise NoJudgeAvailable(
        "No hay un juez en la nube disponible. Define [judge] cloud en svg_lab.toml y la variable "
        "de entorno de su clave, o inicia sesión en Codex."
    )


def resolve_judge(
    cfg: Config,
    prefer: str | None,
    *,
    consent: bool,
    local_ready: bool | None = None,
    codex_available: bool = False,
) -> JudgeChoice:
    """Pick who reviews candidates.

    ``auto`` prefers the local judge whenever one is configured and reachable;
    the cloud is used only with consent and only when no local judge exists.
    ``local`` never touches the cloud. ``cloud`` always needs consent.
    """
    prefer = prefer or cfg.judge_prefer
    local = local_provider(cfg)
    if prefer in ("auto", "local"):
        if local is not None:
            ready = local.ready() if local_ready is None else local_ready
            if ready:
                return JudgeChoice("local", f"{local.name} · {local.model}", local)
        if prefer == "local":
            raise NoJudgeAvailable(
                "El juez local no está disponible. Inicia el servidor del modelo y revisa [local] en svg_lab.toml."
            )
        try:
            return _cloud_route(cfg, consent, codex_available)
        except CloudNotAllowed as exc:
            raise NoJudgeAvailable(f"No hay un juez local activo. {exc}") from exc
    return _cloud_route(cfg, consent, codex_available)


def describe(cfg: Config, *, check_local: bool = True) -> dict:
    """Non-sensitive summary for ``/api/health``."""
    local = local_provider(cfg)
    local_info = {"configured": local is not None}
    if local is not None:
        local_info.update(
            model=local.model,
            host=urlsplit(local.spec.base_url).netloc,
            ready=local.ready() if check_local else None,
        )
    providers = []
    for spec in cfg.cloud.values():
        providers.append(
            {
                "name": spec.name,
                "kind": spec.kind,
                "model": spec.model,
                "ready": make_provider(spec).ready(),
            }
        )
    return {
        "config_source": cfg.source,
        "local": local_info,
        "cloud": {
            "enabled": cfg.cloud_enabled,
            "providers": providers,
            "judge": cfg.cloud_judge,
        },
        "judge_prefer": cfg.judge_prefer,
    }
