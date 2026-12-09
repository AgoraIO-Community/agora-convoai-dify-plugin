import axios from "axios"
import { base_url } from "./constant"

interface GenAgoraDataConfig {
  userId: string | number
  channel: string
}

interface StartRequestConfig {
  channel: string
}

const access = (key: string) => ({ headers: { "X-Agora-Demo-Key": key } })

export const apiGenAgoraData = async (config: GenAgoraDataConfig, key: string) => {
  const url = `${base_url}/convoai-token/${config.channel}/${config.userId}?prepare_call=1`
  const resp: {
    data: {
      app_id: string,
      token: string,
    }
  } = await axios.get(url, access(key))
  return resp.data
}

export const apiStartService = async (
  config: StartRequestConfig, key: string,
): Promise<{
  agent_id: string
}> => {
  const url = `${base_url}/convoai/convoai-start`
  const resp: {
    data: {
      agent_id: string
    }
  } = await axios.post(url, config, access(key))
  return resp.data
}

export const apiStopService = async (agentId: string, key: string) => {
  const url = `${base_url}/convoai/convoai-stop`
  const data = {agent_id: agentId}
  const resp: {
    data: unknown
  } = await axios.post(url, data, access(key))
  return resp.data
}
