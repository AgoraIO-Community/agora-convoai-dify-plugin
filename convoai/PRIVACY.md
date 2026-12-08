# Agora Conversational AI privacy

Dify stores the endpoint settings supplied by the workspace administrator. They include the selected Dify app, Agora credentials, speech-provider settings, a public Dify endpoint URL, and an optional callback key.

When a user starts a session, the plugin authenticates to the Agora Conversational AI API. It sends the channel and participant identifiers, an RTC token when configured, speech-provider settings, and the Dify callback URL and key. The browser uses Agora RTC for voice. Agora and the configured speech providers process audio to provide speech recognition and synthesis. Agora sends conversation input to the configured Dify endpoint. The plugin passes the query and conversation ID to the selected Dify app and streams its response.

The plugin has no separate user database or analytics collector. Storage and retention by Dify, Agora, and the configured providers depend on their policies and workspace settings. The Console setup link contains static referral parameters.

See [Agora privacy information](https://www.agora.io/en/compliance/). Contact the plugin publisher at devx@agora.io.
