## Agora Conversational AI

**Publisher:** Agora
**Version:** 0.0.12
**Type:** extension

[Source repository and support](https://github.com/AgoraIO-Community/agora-convoai-dify-plugin)

### Description

#### Overview

This extension provides an endpoint to make Dify agents work with Agora’s Conversational AI Engine to easily turn your Dify agents into voice assistants.

#### Prerequisites

- **Agora Account**
    You need an Agora account to use the Agora Conversational AI service. You can sign up for a free account at [Agora](https://sso.agora.io/en/signup/).
- **Agora App ID / App Certificate / RESTful Customer ID / RESTful Customer Secret**
    You need to create an Agora project and get the App ID, App Certificate, RESTful Customer ID and RESTful Customer Secret from [Agora Console](https://console.agora.io/projects). Note to enable the Agora Conversational AI service in the Agora Console.
- **TTS Vendor Account**
    You need an account for the TTS vendor you choose. The TTS vendor provides the voice synthesis service for the voice assistant. 

#### Pre-requisites

- Agora account - Get it from [Agora Console](https://sso.agora.io/en/signup/).
- Agora App ID / App Certificate / RESTful Customer ID / RESTful Customer Secret - Get it from [Agora Console](https://console.agora.io/projects), and make sure the "Converstional AI Engine" service has been activated on Agora Console.
- TTS Vendor API Key - From [Microsoft Azure](https://portal.azure.com/) or [11labs](https://elevenlabs.io/app/settings/api-keys).

> Note: Currently this extension is not available to use with Shengwang account. If you are from Mainland China, please make sure you register an account from Agora.

### Migrating from `plutoless/convoai`

Dify identifies this release as `agora/convoai`. Install it alongside the old plugin. Create an endpoint in the new plugin, select the same Dify app, and re-enter the Agora and speech-provider settings from your original credential store. After Dify generates the new endpoint URL, edit that endpoint and save its full HTTPS base URL in **Public Dify endpoint URL**.

Open the new demo, start a conversation, verify a spoken response, and stop the agent. Update callers to use the new endpoint. Keep the old endpoint available until the new one works for those callers.

### Optional developer tools

On your workstation, [Agora CLI](https://github.com/AgoraIO/cli) provides `agora login` and `agora project list` to find an existing project. To use the Agora documentation with a coding assistant, install [Agora Skills](https://github.com/AgoraIO/skills) with `npx skills add github:AgoraIO/skills`. Enter the project settings in Dify.

### Configuration

- **APP**
    To turn a Dify agent into a voice assistant, choose one from your agent library.
- **Agora App ID**
    The Agora App ID to use for RTC service. Get it from [Agora Console](https://console.agora.io/projects). Note to enable the Agora Conversational AI service in the Agora Console.
- **Agora RESTful Customer ID**
    Get the RESTful Customer ID from the RESTful API credentials page in [Agora Console](https://console.agora.io/).
- **Agora RESTful Customer Secret**
    Get the matching customer secret from the RESTful API credentials page in [Agora Console](https://console.agora.io/).
- **ASR Vendor**
    The ASR vendor to use for speech recognition. Choose one from the list below.
  - **Ares**
  - **Azure**

- **ASR Language**
    The BCP-47 language tag identifying the primary language used for agent interaction.
- **ASR Params**
    The parameters for the ASR vendor. The parameters are different for each vendor, please refer to [the documentation](https://docs.agora.io/en/conversational-ai/models/asr/overview) for more information.

- **TTS Vendor**
    The TTS vendor to use for voice synthesis. Choose one from the list below.
  - **Azure**
  - **ElevenLabs**
  - **Cartesia**
  - **OpenAI**
  - **Humeai**

- **TTS Vendor Params**
    The parameters for the TTS vendor. The parameters are different for each vendor, please refer to [the documentation](https://docs.agora.io/en/conversational-ai/models/tts/overview) for more information.
  - **Azure**

    ```json
    {
        "key": "<your api key>",
        "region": "eastasia",
        "voice_name": "en-US-AndrewMultilingualNeural"
    }
    ```

  - **11labs**

    ```json
    {
        "api_key": "<your api key>",
        "model_id": "eleven_flash_v2_5",
        "voice_id": "pNInz6obpgDQGcFmaJgB"
    }
    ```

- **Greeting Message**
    The message to greet the user when the conversation starts.
- **Failure Message**
    The message to tell the user when the conversation fails.
- **Agora App Certificate**
    The Agora App Certificate to use for RTC service. Get it from [Agora Console](https://console.agora.io/projects). Only needed when security token is enabled for your Agora project.
- **API Key**
    An optional bearer key for the Dify completion callback. Restrict access to the voice demo and agent control URLs to the intended audience.

#### Usage

1. Create the endpoint in Dify and copy its public HTTPS base URL, including any path prefix.
2. Edit the endpoint, paste that URL into **Public Dify endpoint URL**, and save.
3. Open `<endpoint-base-url>/convoai-web/index.html` to start a voice conversation.

#### Using API without Web Page

You can also use the API directly without the web page. The API endpoint is:

##### Start Conversation

API Endpoint: `https://qv90***.ai-plugin.io/convoai/convoai-start`

| key | value |
| --- | --- |
| channel | The channel id of the extension |

Example cURL:

```bash
curl 'https://qv90***.ai-plugin.io/convoai/convoai-start' \
  -H 'accept: application/json, text/plain, */*' \
  -H 'accept-language: zh,en;q=0.9,zh-CN;q=0.8' \
  -H 'cache-control: no-cache' \
  -H 'content-type: application/json' \
  --data-raw '{"channel":"example-channel"}'
```

##### Stop Conversation

API Endpoint: `https://qv90***.ai-plugin.io/convoai/convoai-stop`

| key | value |
| --- | --- |
| agent_id | The agent id of the extension |

Example cURL:

```bash
curl 'https://qv90***.ai-plugin.io/convoai/convoai-stop' \
  -H 'accept: application/json, text/plain, */*' \
  -H 'accept-language: zh,en;q=0.9,zh-CN;q=0.8' \
  -H 'cache-control: no-cache' \
  -H 'content-type: application/json' \
  --data-raw '{"agent_id":"1NT29X0ZX0JYPJ96CCL8F4Y4VUEGR566"}'
```

### Build from source

From the repository root, build the demo before packaging the plugin. The web assets are generated from the committed npm lockfile.

```sh
(cd convoai/endpoints/web-dev && npm ci && npm run build)
dify plugin package ./convoai -o agora-convoai-0.0.12.difypkg
```
