import unittest
from unittest.mock import Mock, patch

from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

from endpoints.convoai import ConvoAI


class StartConversationTests(unittest.TestCase):
    def setUp(self):
        self.endpoint = ConvoAI(Mock())
        self.request = Request(EnvironBuilder(method="POST", json={"channel": "demo"}).get_environ())

    @patch("endpoints.convoai.requests.post")
    def test_uses_saved_endpoint_including_its_path(self, post):
        post.return_value = Mock(text="{}", status_code=200)
        settings = {"endpoint_base_url": "https://voice.example/e/demo/"}
        response = self.endpoint.invoke(self.request, {"action": "convoai-start"}, settings)
        self.assertEqual(response.status_code, 200)
        payload = post.call_args.kwargs["json"]
        self.assertEqual(payload["properties"]["llm"]["url"], "https://voice.example/e/demo/convoai/dify-completion")

    @patch("endpoints.convoai.requests.post")
    def test_new_endpoint_prompts_for_its_public_url_before_start(self, post):
        response = self.endpoint.invoke(self.request, {"action": "convoai-start"}, {})
        self.assertEqual(response.status_code, 400)
        post.assert_not_called()
