export enum VideoSourceType {
    CAMERA = 'camera',
    SCREEN = 'screen',
}

// The demo lives under <endpoint>/convoai-web/, including on self-hosted Dify.
export const base_url = new URL("../", window.location.href).href.replace(/\/$/, "")
