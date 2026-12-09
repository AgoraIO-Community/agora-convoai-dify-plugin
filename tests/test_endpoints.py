import base64
import unittest
from unittest.mock import Mock, patch

import requests

from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

from agora_agent.agentkit.token import generate_convo_ai_token
from endpoints.convoai import ConvoAI
from endpoints.convoai_get import ConvoAIGet


class EndpointTests(unittest.TestCase):
    def setUp(self):
        self.session = Mock()
        self.actions = ConvoAI(self.session)
        self.tokens = ConvoAIGet(self.session)
        self.settings = dict(endpoint_base_url="https://voice.example/e/demo",
                             demo_access_key="operator-fixture", api_key="callback-fixture",
                             agora_app_id="1" * 32, agora_app_cert="2" * 32, app={"app_id": "chat"})
        self.headers = {"X-Agora-Demo-Key": self.settings["demo_access_key"]}

    def action(self, action, data=None, headers=None):
        request = Request(EnvironBuilder(method="POST", json=data or {"channel": "demo"},
                                         headers=self.headers if headers is None else headers).get_environ())
        return self.actions.invoke(request, {"action": action}, self.settings)

    def token(self, headers, uid="1", query=None, channel="demo"):
        request = Request(EnvironBuilder(headers=headers, query_string=query).get_environ())
        return self.tokens.invoke(request, {"channel": channel, "uid": uid}, self.settings)

    @patch("endpoints.convoai.requests.post")
    def test_copy_routes_and_base_preserve_deployment_prefix(self, post):
        post.return_value = Mock(text='{"agent_id":"agent1"}', status_code=200)
        for base in ("https://cloud.example", "https://voice.example/prefix/e/demo",
                     "https://voice.example/e/convoai", "https://voice.example/convoai/e/abc",
                     "https://voice.example/convoai-token/e/abc"):
            for suffix in ("", "/", "/convoai", "/convoai/%3Caction%3E", "/convoai/convoai-start",
                           "/convoai-web/index.html", "/convoai-web/<file>", "/convoai-token/<channel>/<uid>"):
                with self.subTest(base=base, suffix=suffix):
                    self.settings["endpoint_base_url"] = base + suffix
                    response = self.action("convoai-start")
                    self.assertEqual(response.status_code, 200)
                    llm = post.call_args.kwargs["json"]["properties"]["llm"]
                    self.assertEqual(llm["url"], base + "/convoai/dify-completion")
                    self.assertEqual(llm["api_key"], self.settings["api_key"])

    @patch("endpoints.convoai.requests.post")
    def test_missing_or_unusable_callback_has_actionable_json_error(self, post):
        for url in ("", "http://voice.example", "https://voice.example:bad",
                    "https://voice.example/e/demo?query=1", "https://voice.example/convoai/unknown",
                    "https://voice.example/e/{hook_id}", "https://voice.example/e/%7Bhook_id%7D",
                    "https://<hook>.example"):
            with self.subTest(url=url):
                self.settings["endpoint_base_url"] = url
                response = self.action("convoai-start")
                self.assertEqual(response.status_code, 400)
                self.assertIn("Public Dify endpoint URL", response.get_json()["message"])
        post.assert_not_called()

    @patch("endpoints.convoai.requests.post")
    def test_controls_require_the_demo_key(self, post):
        for headers in ({}, {"X-Agora-Demo-Key": self.settings["api_key"]}):
            for action in ("convoai-start", "convoai-stop"):
                self.assertEqual(self.action(action, headers=headers).status_code, 401)
            self.assertEqual(self.token(headers).status_code, 401)
        for key in ("", self.settings["api_key"]):
            self.settings["demo_access_key"] = key
            self.assertEqual(self.action("convoai-start").status_code, 503)
            self.assertEqual(self.token(self.headers).status_code, 503)
        post.assert_not_called()

    @patch("endpoints.convoai.requests.post")
    def test_start_requires_callback_key(self, post):
        self.settings.pop("api_key")
        self.assertEqual(self.action("convoai-start").status_code, 400)
        post.assert_not_called()

    def test_completion_key_is_separate_from_browser_key(self):
        data = {"query": "hello"}
        self.assertEqual(self.action("dify-completion", data).status_code, 401)
        chat = self.session.app.chat.invoke
        chat.assert_not_called()
        chat.return_value = [{"answer": "hi"}]
        headers = {"Authorization": "Bearer " + self.settings["api_key"]}
        response = self.action("dify-completion", data, headers)
        self.assertEqual(response.mimetype, "text/event-stream")
        self.assertIn('"answer": "hi"', response.get_data(as_text=True))
        self.settings.pop("api_key")
        self.assertEqual(self.action("dify-completion", data, headers).status_code, 503)

    @patch("endpoints.convoai.requests.post")
    def test_stop_checks_identifier_before_using_credentials(self, post):
        for bad_id in ("", "two words", None):
            self.assertEqual(self.action("convoai-stop", {"agent_id": bad_id}).status_code, 400)
        post.assert_not_called()
        post.return_value = Mock(text="{}", status_code=200)
        self.assertEqual(self.action("convoai-stop", {"agent_id": "agent-1"}).status_code, 200)
        self.assertTrue(post.call_args.args[0].endswith("/agents/agent-1/leave"))

    @patch("endpoints.convoai_get.RtcTokenBuilder.buildTokenWithUid", return_value="test-token")
    def test_token_uses_numeric_uid_and_prevents_caching(self, build):
        self.settings["agora_app_cert"] = "fixture"
        response = self.token(self.headers, "1")
        self.assertEqual(response.get_json()["token"], "test-token")
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertEqual(build.call_args.args[3], 1)
        self.assertEqual(self.token(self.headers, "invalid").status_code, 400)

    @patch("endpoints.convoai.requests.post")
    def test_demo_prepares_call_before_requesting_microphone(self, post):
        for field in ("tts_params", "asr_params"):
            self.settings[field] = "invalid"
            self.assertEqual(self.action("convoai-start").status_code, 400)
            response = self.token(self.headers, query={"prepare_call": "1"})
            self.assertIn("JSON object", response.get_json()["message"])
            del self.settings[field]
        self.settings.pop("endpoint_base_url")
        self.assertEqual(self.token(self.headers, query={"prepare_call": "1"}).status_code, 400)
        self.assertEqual(self.token(self.headers).status_code, 200)
        post.assert_not_called()

    @patch("endpoints.convoai.requests.post")
    def test_agora_timeout_and_network_failure_are_actionable(self, post):
        for error, status in ((requests.Timeout(), 504), (requests.ConnectionError(), 502)):
            post.side_effect = error
            response = self.action("convoai-start")
            self.assertEqual(response.status_code, status)
            self.assertIn("Agora", response.get_json()["message"])

    @patch("endpoints.convoai.requests.post")
    def test_confirmed_expired_session_is_already_stopped(self, post):
        post.return_value.status_code = 404
        post.return_value.json.return_value = {"reason": "TaskNotFound"}
        response = self.action("convoai-stop", {"agent_id": "expired"})
        self.assertEqual(response.status_code, 204)
        post.return_value.json.return_value = {"reason": "Other"}
        post.return_value.text = "{}"
        self.assertEqual(self.action("convoai-stop", {"agent_id": "expired"}).status_code, 404)

    @patch("endpoints.convoai.requests.post")
    def test_project_certificate_signs_agent_start_and_stateless_stop(self, post):
        post.return_value = Mock(text='{"agent_id":"agent-1"}', status_code=200)
        for legacy in ({}, {"agora_restful_customer_id": "old", "agora_restful_customer_secret": "secret"}):
            with self.subTest(legacy=bool(legacy)):
                self.settings.update(legacy)
                with patch("endpoints.agent_auth.generate_convo_ai_token", wraps=generate_convo_ai_token) as sign:
                    started = self.action("convoai-start", {"channel": "demo", "agent_rtc_uid": "17"})
                    self.assertEqual(started.status_code, 200)
                    kwargs = post.call_args.kwargs
                    token = kwargs["json"]["properties"]["token"]
                    self.assertTrue(token.startswith("007"))
                    self.assertEqual(kwargs["json"]["properties"]["agent_rtc_uid"], "17")
                    self.assertEqual(kwargs["headers"]["Authorization"], f"agora token={token}")
                    self.assertNotIn(token, started.get_data(as_text=True))
                    self.assertEqual(sign.call_args.kwargs["channel_name"], "demo")
                    self.assertEqual(sign.call_args.kwargs["uid"], 17)
                    self.assertEqual(self.action("convoai-stop", {"agent_id": "agent-1"}).status_code, 200)
                    self.assertEqual(sign.call_args.kwargs["channel_name"], "stop")
                    self.assertEqual(sign.call_args.kwargs["uid"], 0)
                    self.assertTrue(post.call_args.kwargs["headers"]["Authorization"].startswith("agora token=007"))

    @patch("endpoints.convoai.requests.post")
    def test_legacy_basic_uses_existing_credentials_without_certificate(self, post):
        del self.settings["agora_app_cert"]
        self.settings.update(agora_restful_customer_id="old", agora_restful_customer_secret="secret")
        expected = "Basic " + base64.b64encode(b"old:secret").decode()
        post.return_value = Mock(text="{}", status_code=200)
        self.assertEqual(self.action("convoai-start").status_code, 200)
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], expected)
        self.assertEqual(post.call_args.kwargs["json"]["properties"]["token"], "")
        self.assertEqual(self.action("convoai-stop", {"agent_id": "legacy"}).status_code, 200)
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], expected)
        self.assertEqual(self.token(self.headers, query={"prepare_call": "1"}).status_code, 200)

    @patch("endpoints.convoai.requests.post")
    def test_invalid_setup_fails_before_call_and_does_not_downgrade(self, post):
        for cert, secret in (("", ""), ("invalid", "legacy")):
            self.settings.update(agora_app_cert=cert, agora_restful_customer_id="old",
                                 agora_restful_customer_secret=secret)
            self.assertEqual(self.token(self.headers, query={"prepare_call": "1"}).status_code, 400)
            self.assertEqual(self.action("convoai-start").status_code, 400)
            self.assertEqual(self.action("convoai-stop", {"agent_id": "agent-1"}).status_code, 400)
        post.assert_not_called()

    @patch("endpoints.convoai.requests.post")
    def test_preserves_default_and_auto_assigned_agent_uid(self, post):
        post.return_value = Mock(text="{}", status_code=200)
        for uid, expected in ((None, "10000"), (0, "10000"), ("0", "0")):
            with self.subTest(uid=uid):
                result = self.action("convoai-start", {"channel": "demo", "agent_rtc_uid": uid})
                self.assertEqual(result.status_code, 200)
                self.assertEqual(post.call_args.kwargs["json"]["properties"]["agent_rtc_uid"], expected)

    @patch("endpoints.convoai.requests.post")
    def test_channel_limit_is_measured_in_bytes(self, post):
        for channel in ("x" * 65, "语" * 22):
            self.assertEqual(self.action("convoai-start", {"channel": channel}).status_code, 400)
            self.assertEqual(self.token(self.headers, channel=channel).status_code, 400)
        post.assert_not_called()
        self.assertEqual(self.token(self.headers, channel="x" * 64).status_code, 200)

    @patch("endpoints.convoai.requests.post")
    def test_invalid_agent_uid_does_not_start_a_session(self, post):
        for uid in ("abc", -1, True, 4294967296):
            self.assertEqual(self.action("convoai-start", {"channel": "demo", "agent_rtc_uid": uid}).status_code, 400)
        post.assert_not_called()

    def test_completion_requires_a_json_object(self):
        headers = {"Authorization": "Bearer " + self.settings["api_key"]}
        request = Request(EnvironBuilder(method="POST", data="hello", headers=headers).get_environ())
        response = self.actions.invoke(request, {"action": "dify-completion"}, self.settings)
        self.assertEqual(response.status_code, 400)
        self.assertIn("JSON", response.get_json()["message"])
