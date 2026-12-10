# SPDX-License-Identifier: LicenseRef-Sluka
# Copyright (c) 2026 Sluka. Part of Sluka Desktop; see LICENSE.txt.
"""
The translators a line may be put into another language by, besides Google
Translate (which Sluka's engine asks, bar.py translate_line): DeepL and
Microsoft Translator (Bing's), each through its official API, with a free
key of the user's own -- DeepL API Free (500,000 characters a month) and
Microsoft's Azure Translator, free tier F0 (2 million a month).  Nothing
here goes round a service's terms: without a key, those two are not used.

The keys are kept on this computer only, in data/translators.json, and sent
to their own service alone, with the line to translate.  They are never
written to the log, and the app's pages are told only whether one is there
(and its last four characters), never the key itself.

Used by the bars that show Bar 1's line in another language (bars.py).
"""

from __future__ import annotations

import json
import logging
import re
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

log = logging.getLogger(__name__)

#: The translators, as the settings name them.
NAMES = ("google", "deepl", "microsoft")
LABELS = {"google": "Google Translate", "deepl": "DeepL", "microsoft": "Microsoft Translator"}
#: How long a translation is waited for.
TIMEOUT = 12.0
#: A key as it may be kept: printable, no spaces, not absurdly long.
KEY = re.compile(r"^[\x21-\x7e]{8,200}$")
REGION = re.compile(r"^[a-z0-9-]{0,40}$")
USER_AGENT = "Sluka-Desktop (line translation; +https://sluka.app)"

DEEPL_FREE = "https://api-free.deepl.com/v2/translate"
DEEPL_PRO = "https://api.deepl.com/v2/translate"
MICROSOFT = "https://api.cognitive.microsofttranslator.com/translate"

#: Sluka's languages (lib/languages.js ids) as DeepL names a target: those it has; None for those it has not.
DEEPL_TARGETS = {
    "zh": "ZH-HANS", "ja": "JA", "ko": "KO", "it": "IT", "fr": "FR", "es": "ES", "pt": "PT-BR", "de": "DE", "nl": "NL",
    "sv": "SV", "da": "DA", "nb": "NB", "pl": "PL", "tr": "TR", "id": "ID", "fi": "FI", "el": "EL", "ru": "RU",
    "uk": "UK", "en": "EN-US", "ar": "AR", "vi": "VI", "th": "TH",
}
#: ... and as Microsoft does (where it is not the id itself).
MICROSOFT_TARGETS = {"zh": "zh-Hans", "yue": "yue", "nb": "nb", "pt": "pt"}


class TranslateError(Exception):
    """A line not translated: the message says why, in words for the menu."""


def deepl_target(lang: str) -> str | None:
    return DEEPL_TARGETS.get(str(lang or "").split("-")[0].lower())


def microsoft_target(lang: str) -> str:
    base = str(lang or "").strip()
    return MICROSOFT_TARGETS.get(base.lower(), base.lower())


class Keys:
    """The users' own keys for DeepL and Microsoft, kept in data/translators.json."""

    def __init__(self, folder):
        self.file = Path(folder) / "translators.json"
        self._lock = threading.Lock()
        self._keys = self._load()

    def _load(self) -> dict:
        try:
            found = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            found = {}
        out = {"deepl": "", "microsoft": "", "microsoft_region": ""}
        if isinstance(found, dict):
            for name in ("deepl", "microsoft"):
                value = found.get(name)
                if isinstance(value, str) and KEY.match(value):
                    out[name] = value
            region = found.get("microsoft_region")
            if isinstance(region, str) and REGION.match(region.strip().lower()):
                out["microsoft_region"] = region.strip().lower()
        return out

    def get(self, name: str) -> str:
        with self._lock:
            return self._keys.get(name, "")

    def set(self, changes: dict) -> dict:
        """Keys given ("" takes one away): {"ok", "error"}; a key that cannot be one is refused, and nothing is kept."""
        clean = {}
        for name in ("deepl", "microsoft"):
            if name in changes:
                value = str(changes.get(name) or "").strip()
                if value and not KEY.match(value):
                    return {"ok": False, "error": f"That does not look like a {LABELS[name]} key."}
                clean[name] = value
        if "microsoft_region" in changes:
            region = str(changes.get("microsoft_region") or "").strip().lower()
            if not REGION.match(region):
                return {"ok": False, "error": "A region is a word like westeurope (or nothing, for a global key)."}
            clean["microsoft_region"] = region
        with self._lock:
            self._keys.update(clean)
            keep = dict(self._keys)
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            partial = self.file.with_suffix(".json.new")
            partial.write_text(json.dumps(keep, indent=1), encoding="utf-8")
            partial.replace(self.file)
        except OSError as err:
            log.warning("the translators' keys could not be kept: %s", err)
            return {"ok": False, "error": "The key could not be kept on this computer."}
        return {"ok": True}

    def told(self) -> dict:
        """What a page may know of them: whether each is there, its last four characters, and the region."""
        with self._lock:
            keys = dict(self._keys)
        return {
            "deepl": bool(keys["deepl"]), "deepl_end": keys["deepl"][-4:] if keys["deepl"] else "",
            "microsoft": bool(keys["microsoft"]), "microsoft_end": keys["microsoft"][-4:] if keys["microsoft"] else "",
            "microsoft_region": keys["microsoft_region"],
        }


def _post(opener, url: str, body: bytes, headers: dict, timeout: float):
    request = urllib.request.Request(url, data=body, method="POST",
                                     headers={"User-Agent": USER_AGENT, "Content-Type": "application/json", **headers})
    return opener.open(request, timeout=timeout)


def _error_text(err: urllib.error.HTTPError) -> str:
    try:
        raw = err.read(20000).decode("utf-8", "replace")
        data = json.loads(raw)
    except (OSError, ValueError):
        return ""
    if isinstance(data, dict):
        inner = data.get("error")
        if isinstance(inner, dict):
            return str(inner.get("message") or "")[:200]
        return str(data.get("message") or "")[:200]
    return ""


def deepl(opener, key: str, text: str, to: str, timeout: float = TIMEOUT) -> str:
    """``text`` put into Sluka's language ``to`` by DeepL (the API Free endpoint for a key ending in ":fx")."""
    if not key:
        raise TranslateError("DeepL needs your own free key: paste it in, under the bar's tab.")
    target = deepl_target(to)
    if not target:
        raise TranslateError("DeepL does not translate into this language: choose Google or Microsoft for this bar.")
    url = DEEPL_FREE if key.endswith(":fx") else DEEPL_PRO
    body = json.dumps({"text": [text], "target_lang": target}).encode("utf-8")
    try:
        with _post(opener, url, body, {"Authorization": f"DeepL-Auth-Key {key}"}, timeout) as r:
            data = json.loads(r.read(2_000_000).decode("utf-8"))
    except urllib.error.HTTPError as err:
        said = _error_text(err)
        if err.code in (401, 403):
            raise TranslateError("DeepL did not take the key: check it under the bar's tab.") from None
        if err.code == 456:
            raise TranslateError("This month's DeepL characters are used up (the free plan's 500,000).") from None
        if err.code == 429:
            raise TranslateError("DeepL asked for a pause: too many lines at once.") from None
        raise TranslateError(f"DeepL said no ({err.code}{': ' + said if said else ''}).") from None
    except (OSError, ValueError) as err:
        raise TranslateError(f"DeepL could not be reached ({err.__class__.__name__}).") from None
    items = data.get("translations") if isinstance(data, dict) else None
    if not isinstance(items, list) or not items or not isinstance(items[0], dict):
        raise TranslateError("DeepL gave no translation.")
    return str(items[0].get("text") or "").strip()


def microsoft(opener, key: str, region: str, text: str, to: str, timeout: float = TIMEOUT) -> str:
    """``text`` put into Sluka's language ``to`` by Microsoft Translator (Azure; ``region`` where the key is a
    regional one)."""
    if not key:
        raise TranslateError("Microsoft Translator needs your own free key: paste it in, under the bar's tab.")
    query = urllib.parse.urlencode({"api-version": "3.0", "to": microsoft_target(to)})
    headers = {"Ocp-Apim-Subscription-Key": key}
    if region and region != "global":
        headers["Ocp-Apim-Subscription-Region"] = region
    body = json.dumps([{"Text": text}]).encode("utf-8")
    try:
        with _post(opener, f"{MICROSOFT}?{query}", body, headers, timeout) as r:
            data = json.loads(r.read(2_000_000).decode("utf-8"))
    except urllib.error.HTTPError as err:
        said = _error_text(err)
        if err.code == 401:
            raise TranslateError("Microsoft did not take the key (or its region): check them under the bar's tab.") from None
        if err.code == 403:
            raise TranslateError("This month's Microsoft characters are used up (the free tier's 2 million).") from None
        if err.code == 429:
            raise TranslateError("Microsoft asked for a pause: too many lines at once.") from None
        if err.code == 400 and said:
            raise TranslateError(f"Microsoft said no: {said}") from None
        raise TranslateError(f"Microsoft said no ({err.code}).") from None
    except (OSError, ValueError) as err:
        raise TranslateError(f"Microsoft could not be reached ({err.__class__.__name__}).") from None
    first = data[0] if isinstance(data, list) and data and isinstance(data[0], dict) else {}
    items = first.get("translations")
    if not isinstance(items, list) or not items or not isinstance(items[0], dict):
        raise TranslateError("Microsoft gave no translation.")
    return str(items[0].get("text") or "").strip()
