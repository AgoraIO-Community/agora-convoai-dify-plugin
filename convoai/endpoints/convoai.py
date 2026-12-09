from collections.abc import Mapping
import json
from typing import Optional
import re

from endpoints.access import problem, require_demo_key, same_secret
from endpoints.agent_auth import agent_authorization
from endpoints.configuration import call_configuration

from werkzeug import Request, Response
import requests
from dify_plugin import Endpoint


class ConvoAI(Endpoint):
    def _invoke(self, r: Request, values: Mapping, settings: Mapping) -> Response:
        """
        Invokes the endpoint with the given request.
        """
        route = values.get("action")

        if route == "dify-completion":
            return self._dify_completion(r, values, settings)
        if route in ("convoai-start", "convoai-stop"):
            denied = require_demo_key(r, settings)
            if denied is not None:
                return denied
            try:
                if route == "convoai-start":
                    return self._convoai_start(r, values, settings)
                return self._convoai_stop(r, values, settings)
            except requests.Timeout:
                return problem("Agora did not respond in time. Check the session in Agora Console.", 504)
            except requests.ConnectionError:
                return problem("Could not reach Agora. Check connectivity and retry.", 502)

        return Response("no action found", status=404, content_type="text/html")

    def _dify_completion(self, r: Request, values: Mapping, settings: Mapping) -> Response:
        app: Optional[dict] = settings.get("app")
        if not app:
            return Response("App is required", status=400)

        api_key = settings.get("api_key")
        if not api_key or same_secret(api_key, settings.get("demo_access_key")):
            return problem("Configure a separate completion callback key in Dify.", 503)
        if not same_secret(f"Bearer {api_key}", r.headers.get("Authorization")):
            return problem("Unauthorized", 401)


        data = r.get_json(silent=True)
        if not isinstance(data, dict):
            return problem("Send a JSON object containing the query.", 400)
        query = data.get("query")
        conversation_id = data.get("conversation_id")

        if not query:
            return Response("Query is required", status=400)

        def generator():
            response = self.session.app.chat.invoke(
                app_id=app.get("app_id"),
                query=query,
                inputs={},
                conversation_id=conversation_id,
                response_mode="streaming",
            )

            for chunk in response:
                yield f"data:{json.dumps(chunk)}\n\n"

        return Response(generator(), status=200, content_type="text/event-stream")

    def _convoai_start(self, r: Request, values: Mapping, settings: Mapping) -> Response:

        data = r.get_json(silent=True)
        if not isinstance(data, dict) or not isinstance(data.get("channel"), str) or not data["channel"]:
            return problem("A channel name is required.", 400)
        try:
            dify_url, tts_params, asr_params = call_configuration(settings)
        except ValueError as exc:
            return problem(str(exc), 400)
        dify_chat_user = data.get("dify_chat_user") or "user"
        uid = data.get("agent_rtc_uid", 10000)
        if not re.fullmatch(r"[0-9]{1,10}", str(uid)) or not 1 <= int(uid) <= 0xffffffff:
            return problem("Agent RTC UID must be a number between 1 and 4294967295.", 400)
        agent_rtc_uid = int(uid)
        channel = data["channel"]
        try:
            authorization, agora_token = agent_authorization(settings, channel, agent_rtc_uid)
        except ValueError as exc:
            return problem(str(exc), 400)

        # app params
        agora_app_id = settings.get("agora_app_id")
        greeting_message = settings.get("greeting_message") or ""
        failure_message = settings.get("failure_message") or "Something is wrong with the system. Please try again later."

        api_key = settings.get("api_key") or ""

        tts_vendor = settings.get("tts_vendor")
        asr_vendor = settings.get("asr_vendor")
        asr_language = settings.get("asr_language") or "en-US"

        # Define the data (payload)
        data = {
            "name": channel,
            "properties": {
                "channel": channel,
                "token": agora_token,
                "agent_rtc_uid": f"{agent_rtc_uid}",
                "remote_rtc_uids": ["*"],
                "idle_timeout": 30,
                "advanced_features": {
                    "enable_aivad": False,
                    "enable_bhvs": True
                },
                "llm": {
                    "url": dify_url,
                    "api_key": api_key,
                    "system_messages": [],
                    "max_history": 10,
                    "greeting_message": greeting_message,
                    "failure_message": failure_message,
                    "params": {
                        "user": dify_chat_user
                    },
                    "style": "dify"
                },
                "tts": {
                    "vendor": tts_vendor,
                    "params": tts_params
                },
                "asr": {
                    "vendor": asr_vendor,
                    "params": asr_params,
                    "language": asr_language
                },
                "parameters": {
                    "enable_flexible": True
                }
            }
        }

        url = f"https://api.agora.io/api/conversational-ai-agent/v2/projects/{agora_app_id}/join"
        headers = {"Authorization": authorization}
        response = requests.post(url, headers=headers, json=data, timeout=30)

        return Response(response.text, status=response.status_code, content_type="application/json")
    
    def _convoai_stop(self, r: Request, values: Mapping, settings: Mapping) -> Response:
        data = r.get_json(silent=True)
        agent_id = data.get("agent_id") if isinstance(data, dict) else None
        if not isinstance(agent_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", agent_id):
            return problem("A valid Agora agent ID is required.", 400)
        app_id = settings.get("agora_app_id")
        # Match Agora.stop_agent: a stateless stop only needs the project and agent ID.
        try:
            authorization, _ = agent_authorization(settings, "stop", 0)
        except ValueError as exc:
            return problem(str(exc), 400)
        url = f"https://api.agora.io/api/conversational-ai-agent/v2/projects/{app_id}/agents/{agent_id}/leave"
        headers = {"Authorization": authorization, "Content-Type": "application/json"}
        response = requests.post(url, headers=headers, timeout=30)
        if response.status_code == 404:
            try:
                error = response.json()
            except ValueError:
                error = None
            if isinstance(error, dict) and error.get("reason") == "TaskNotFound":
                return Response(status=204)
        return Response(response.text, status=response.status_code, content_type="application/json")
