import base64
from collections.abc import Mapping
import json
from typing import Optional
import re

from endpoints.access import problem, require_demo_key, same_secret
from endpoints.configuration import call_configuration

from werkzeug import Request, Response
import requests
from dify_plugin import Endpoint
from agora_token_builder import RtcTokenBuilder
import time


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
        agent_rtc_uid = data.get("agent_rtc_uid") or 10000
        channel = data.get("channel")

        # app params
        agora_app_id = settings.get("agora_app_id")
        agora_app_cert = settings.get("agora_app_cert")
        agora_restful_customer_id = settings.get("agora_restful_customer_id")
        agora_restful_customer_secret = settings.get("agora_restful_customer_secret")
        greeting_message = settings.get("greeting_message") or ""
        failure_message = settings.get("failure_message") or "Something is wrong with the system. Please try again later."

        api_key = settings.get("api_key") or ""

        tts_vendor = settings.get("tts_vendor")
        asr_vendor = settings.get("asr_vendor")
        asr_language = settings.get("asr_language") or "en-US"

        # Combine the credentials
        credentials = f"{agora_restful_customer_id}:{agora_restful_customer_secret}"
        # Encode in Base64
        encoded_credentials = base64.b64encode(credentials.encode("utf-8")).decode("utf-8")

        agora_token = ""
        if agora_app_id and agora_app_cert:
            # Get the current time in seconds since Unix epoch
            current_timestamp = int(time.time())
            # Add 1 hour (3600 seconds)
            privilegeExpireTs = current_timestamp + 3600
            agora_token = RtcTokenBuilder.buildTokenWithUid(agora_app_id, agora_app_cert, channel, agent_rtc_uid, 1, privilegeExpireTs)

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

        # print("Data to be sent:", json.dumps(data, indent=2))

        url = f"https://api.agora.io/api/conversational-ai-agent/v2/projects/{agora_app_id}/join"

        # raise Exception(json.dumps(data))

        # Set the headers to specify that the content is JSON
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Basic {encoded_credentials}"
        }
        # Send the POST request
        response = requests.post(url, headers=headers, json=data, timeout=30)

        return Response(response.text, status=response.status_code, content_type="application/json")
    
    def _convoai_stop(self, r: Request, values: Mapping, settings: Mapping) -> Response:
        data = r.get_json(silent=True)
        agent_id = data.get("agent_id") if isinstance(data, dict) else None
        if not isinstance(agent_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", agent_id):
            return problem("A valid Agora agent ID is required.", 400)
        app_id = settings.get("agora_app_id")
        credentials = f"{settings.get('agora_restful_customer_id')}:{settings.get('agora_restful_customer_secret')}"
        encoded_credentials = base64.b64encode(credentials.encode("utf-8")).decode("utf-8")
        url = f"https://api.agora.io/api/conversational-ai-agent/v2/projects/{app_id}/agents/{agent_id}/leave"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Basic {encoded_credentials}"
        }
        response = requests.post(url, headers=headers, timeout=30)
        if response.status_code == 404:
            try:
                error = response.json()
            except ValueError:
                error = None
            if isinstance(error, dict) and error.get("reason") == "TaskNotFound":
                return Response(status=204)
        return Response(response.text, status=response.status_code, content_type="application/json")
