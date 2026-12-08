import hmac
import json

from werkzeug import Response


def problem(message, status):
    return Response(json.dumps({"message": message}), status=status, mimetype="application/json")


def same_secret(expected, supplied):
    return bool(expected and supplied and hmac.compare_digest(expected.encode(), supplied.encode()))


def require_demo_key(request, settings):
    configured = settings.get("demo_access_key")
    if not configured or same_secret(configured, settings.get("api_key")):
        return problem("Set a separate Demo access key in the Dify endpoint settings.", 503)
    if not same_secret(configured, request.headers.get("X-Agora-Demo-Key")):
        return problem("Enter the demo access key supplied by the endpoint administrator.", 401)
    return None
