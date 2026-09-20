"""Provider registry. Each provider module registers itself here."""

from zenrouter.providers.cloudflare import Cloudflare
from zenrouter.providers.deepai import DeepAI
from zenrouter.providers.freeai import API_URL, DEFAULT_MODEL, FreeAI
from zenrouter.providers.telnyx import Telnyx

PROVIDERS = {"freeai": FreeAI, "deepai": DeepAI, "cloudflare": Cloudflare, "telnyx": Telnyx}

__all__ = ["API_URL", "DEFAULT_MODEL", "PROVIDERS", "Cloudflare", "DeepAI", "FreeAI", "Telnyx"]
