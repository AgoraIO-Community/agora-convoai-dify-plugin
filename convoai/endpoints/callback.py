import re
from urllib.parse import unquote, urlsplit


def completion_url(value):
    """Accept an endpoint base or a route copied from its Dify card."""
    value = (value or "").strip()
    if not value or re.search(r"[\s\\?#\x00-\x1f]", value):
        return None
    try:
        url = urlsplit(value)
        if (url.scheme != "https" or not url.hostname or url.username is not None
                or url.port == 0 or url.netloc.endswith(":")):
            return None
    except ValueError:
        return None

    parts = url.path.strip("/").split("/") if url.path.strip("/") else []
    decoded = [unquote(part) for part in parts]
    if any(not part or part in (".", "..") or re.search(r"[/\\?#\s\x00-\x1f]", part)
           for part in decoded):
        return None
    for i, route in enumerate(decoded):
        # The slug following /e/ belongs to the workspace, even if it looks like a route.
        if i and decoded[i - 1] == "e":
            continue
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
