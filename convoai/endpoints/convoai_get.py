from collections.abc import Mapping
import json

from werkzeug import Request, Response
from dify_plugin import Endpoint
from endpoints.access import problem, require_demo_key
from endpoints.agent_auth import validate_agent_credentials
from endpoints.configuration import call_configuration, valid_channel
from agora_token_builder import RtcTokenBuilder
import time


class ConvoAIGet(Endpoint):
    def _invoke(self, r: Request, values: Mapping, settings: Mapping) -> Response:
        """
        Invokes the endpoint with the given request.
        """
        denied = require_demo_key(r, settings)
        if denied is not None:
            return denied
        if r.args.get("prepare_call") == "1":
            try:
                call_configuration(settings)
                validate_agent_credentials(settings)
            except ValueError as exc:
                return problem(str(exc), 400)
        response = self._generate_token(r, values, settings)
        response.headers["Cache-Control"] = "no-store"
        return response
    
    def _generate_token(self, r: Request, values: Mapping, settings: Mapping) -> Response:
        channel = values.get("channel")
        uid = values.get("uid")

        if not valid_channel(channel):
            return problem("Use a channel name of 1 to 64 UTF-8 bytes.", 400)

        try:
            uid = int(uid or 0)
        except (ValueError, TypeError):
            return problem("RTC UID must be a number.", 400)
        if not 0 <= uid <= 0xffffffff:
            return problem("RTC UID must be an unsigned 32-bit integer.", 400)

        app_id = settings.get("agora_app_id")
        app_cert = settings.get("agora_app_cert")

        if not app_id:
            return Response("App ID is required", status=400)

        token = app_id

        result = {
            "token": token,
            "app_id": app_id,
        }

        if not app_cert:
            return Response(json.dumps(result), status=200, content_type="application/json")

        # Get the current time in seconds since Unix epoch
        current_timestamp = int(time.time())
        # Add 1 hour (3600 seconds)
        privilegeExpireTs = current_timestamp + 3600
        token = RtcTokenBuilder.buildTokenWithUid(app_id, app_cert, channel, uid, 1, privilegeExpireTs)

        result = {
            "token": token,
            "app_id": app_id,
        }

        return Response(
            json.dumps(result),
            status=200,
            content_type="application/json"
        )
