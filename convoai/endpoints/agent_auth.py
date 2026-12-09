import base64
import re

from agora_agent.agentkit.token import generate_convo_ai_token


def validate_agent_credentials(settings):
    if not re.fullmatch(r"[a-fA-F0-9]{32}", settings.get("agora_app_id") or ""):
        raise ValueError("Set the 32-character Agora App ID in the Dify endpoint settings.")
    certificate = settings.get("agora_app_cert")
    if certificate:
        if not re.fullmatch(r"[a-fA-F0-9]{32}", certificate):
            raise ValueError("Check the 32-character Agora App Certificate in the Dify endpoint settings.")
    elif not (settings.get("agora_restful_customer_id") and settings.get("agora_restful_customer_secret")):
        raise ValueError("Set the Agora App Certificate, or both RESTful customer credentials for a legacy project.")


def agent_authorization(settings, channel, uid):
    validate_agent_credentials(settings)
    if settings.get("agora_app_cert"):
        token = generate_convo_ai_token(
            app_id=settings["agora_app_id"],
            app_certificate=settings["agora_app_cert"],
            channel_name=channel,
            uid=uid,
            token_expire=3600,
        )
        return f"agora token={token}", token

    credentials = f"{settings['agora_restful_customer_id']}:{settings['agora_restful_customer_secret']}"
    encoded = base64.b64encode(credentials.encode()).decode("ascii")
    return f"Basic {encoded}", ""
