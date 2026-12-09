import json
import re
from urllib.parse import unquote, urlsplit


def valid_channel(channel):
    if not isinstance(channel, str) or not channel or len(channel) > 64:
        return False
    try:
        return len(channel.encode("utf-8")) <= 64
    except UnicodeEncodeError:
        return False


def completion_url(value):
    """Accept an endpoint base or a route copied from its Dify card."""
    value = (value or "").strip()
    if not value or re.search(r"[\s\\?#\x00-\x1f]", value):
        return None
    try:
        url = urlsplit(value)
        if (url.scheme != "https" or not url.hostname or url.username is not None
or url.port == 0 or url.netloc.endswith(":") or re.search(r"[%<>{}]", url.netloc)):
            return None
    except ValueError:
        return None

    parts = url.path.strip("/").split("/") if url.path.strip("/") else []
    decoded = [unquote(part) for part in parts]
    if any(not part or part in (".", "..") or re.search(r"[/\\?#{}\s\x00-\x1f]", part)
           for part in decoded):
        return None
    # A Dify /e/<slug> base can itself contain route names in its prefix or slug.
    route_start = 0
    for i in range(len(decoded) - 1):
        if i >= route_start and decoded[i] == "e":
            route_start = i + 2
    for i in range(route_start, len(decoded)):
        route = decoded[i]
        tail = decoded[i + 1:]
        if route == "convoai":
            if tail and tail not in (["<action>"], ["convoai-start"], ["convoai-stop"], ["dify-completion"]):
                return None
        elif route == "convoai-web":
            if tail not in (["<file>"], ["index.html"]):
                return None
        elif route == "convoai-token":
            if len(tail) != 2:
                return None
        else:
            continue
        parts = parts[:i]
        break
    if any("<" in unquote(part) or ">" in unquote(part) for part in parts):
        return None
    path = "/".join([*parts, "convoai", "dify-completion"])
    return f"https://{url.netloc}/{path}"


def speech_parameters(value, field):
    try:
        result = json.loads(value)
    except (TypeError, ValueError):
        result = None
    if not isinstance(result, dict):
        raise ValueError(f"Set {field} to a JSON object in the Dify endpoint settings.")
    return result


def call_configuration(settings):
    callback = completion_url(settings.get("endpoint_base_url"))
    if callback is None:
        raise ValueError("Copy the public HTTPS URL from the Dify endpoint card, paste it into Public Dify endpoint URL, and save.")
    if not settings.get("api_key"):
        raise ValueError("Set the completion callback key in the Dify endpoint settings.")
    tts = speech_parameters(settings.get("tts_params") or "{}", "TTS Vendor Params")
    asr = settings.get("asr_params")
    return callback, tts, speech_parameters(asr, "ASR Params") if asr else None
