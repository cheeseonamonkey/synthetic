"""Synthetic for A0Lite: one annotated class on a0_llm_wiring.

The class below is the whole provider: its values are class attributes
and its labelled methods are the catalog and the preflight. All
machinery — HTTP sources, discovery, catalog policy — is a0_llm_wiring's
shared provider core; the lifecycle plumbing (preset merge, verified
listing, fail-closed selection and save validation) is a0_llm_wiring's
providers module. If a0_llm_wiring is disabled or absent, the import below
fails and this plugin does not load — fail-closed, by design.
"""
import types

from core import config
from plugins.cheeseonamonkey.a0_llm_wiring.extensions.decorators import (
    Provider, catalog, preflight)
from plugins.cheeseonamonkey.a0_llm_wiring.helpers import provider_core as core

TIMEOUT = 10.0


class Synthetic(Provider):
    name = "synthetic"
    title = "Synthetic"
    description = "Hosted open models, subscription and usage-based API"
    url = "https://api.synthetic.new/openai/v1"
    key = "$SYNTHETIC_API_KEY"
    api = "openai-chat"

    def __init__(self):
        self._known = {}  # model id -> last verified catalog entry
        self._provider = None

    def _discovery(self, provider):
        settings = config.load().get("providers", {}).get(provider.name, {})
        fixture = settings.get("catalogFixture") or {}
        urls = core.catalog_urls(self.name, provider.url, fixture)
        credential = config.resolve(provider.key) or None
        sources = core.create_http_sources(urls, credential=credential,
                                           timeout=TIMEOUT)
        return core.create_discovery(sources, timeout=TIMEOUT)

    async def _refresh(self, provider):
        catalog = await self._discovery(provider).refresh()
        self._known = {entry["id"]: entry
                       for entry in catalog.get("models", [])
                       if isinstance(entry, dict)
                       and isinstance(entry.get("id"), str)}
        return catalog

    def _host_provider(self):
        if self._provider is not None:
            return self._provider
        entry = config.load().get("providers", {}).get(self.name, {})
        return types.SimpleNamespace(
            name=self.name, url=entry.get("url", self.url),
            key=entry.get("key", self.key))

    @catalog
    async def models(self, provider):
        self._provider = provider
        catalog = await self._refresh(provider)
        return {"availability": catalog.get("availability", "verified"),
                "models": core.catalog_rows(catalog.get("models", []))}

    @preflight
    async def check(self, model, row):
        provider = self._host_provider()
        previous = self._known.get(model, {})
        catalog = await self._refresh(provider)
        result = core.reconcile({
            "reference": {"provider": self.name, "id": model},
            "current": catalog,
            "previous": previous,
        }, provider=self.name)
        action = result.get("action")
        if action in ("use", "ignore"):
            return
        if action == "confirm":
            raise RuntimeError(
                f"{self.name}: model {model} changed from free to paid; "
                "explicit confirmation is required before inference")
        if result.get("reason") == "removed":
            raise RuntimeError(
                f"{self.name}: model {model} is no longer available; "
                "it was removed from the provider roster")
        raise RuntimeError(
            f"{self.name}: model {model} is unavailable; "
            "its selection could not be verified")
