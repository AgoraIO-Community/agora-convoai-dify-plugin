import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useEffect, useRef, useState } from "react"
import { CallSession } from "./common/call-session"
import { rtcManager } from "./manager/rtc/rtc"
import { useAppSelector } from "./common/hooks"
import { Loader2 } from "lucide-react"
import { apiStartService, apiStopService } from "./common/request"
import MicrophoneBlock from "./components/ui/microphone"
import { IRtcUser, IUserTracks } from "./manager/rtc/types"
import { IMicrophoneAudioTrack } from "agora-rtc-sdk-ng"
import RemoteAudio from "./components/ui/remote-audio"
import { toast } from "sonner"
import { AxiosError } from "axios"

export default function CardWithForm() {
  const [session] = useState(() => new CallSession())
  const busy = useRef(false)
  const [demoKey, setDemoKey] = useState("")
  const [retryStop, setRetryStop] = useState(false)
  const [channelName] = useState<string>(`${Math.random().toString(36).substring(4)}`)
  const [loading, setLoading] = useState<boolean>(false)
  const [audioTrack, setAudioTrack] = useState<IMicrophoneAudioTrack | undefined>(undefined)
  const [remoteuser, setRemoteUser] = useState<IRtcUser>()
  const selectedMicrophone = useAppSelector((state) => state.global.selectedMicrophone)

  useEffect(() => {
    const tracksChanged = (tracks: IUserTracks) => setAudioTrack(tracks.audioTrack)
    const userChanged = (user: IRtcUser) => setRemoteUser(user)
    rtcManager.on("localTracksChanged", tracksChanged)
    rtcManager.on("remoteUserChanged", userChanged)
    return () => {
      rtcManager.off("localTracksChanged", tracksChanged)
      rtcManager.off("remoteUserChanged", userChanged)
    }
  }, [])

  const onClick = async () => {
    if (busy.current) return
    busy.current = true
    setLoading(true)
    const controls = {
      startAgent: async () => (await apiStartService({ channel: channelName }, demoKey)).agent_id,
      stopAgent: async (id: string) => { await apiStopService(id, demoKey) },
      joinRTC: async () => {
        await rtcManager.join({ channel: channelName, userId: 1 }, demoKey)
        await rtcManager.createMicrophoneAudioTrack(selectedMicrophone)
        await rtcManager.publish()
      },
      leaveRTC: async () => {
        setAudioTrack(undefined)
        setRemoteUser(undefined)
        await rtcManager.destroy()
      },
    }
    try {
      if (session.needsStop) await session.stop(controls)
      else await session.start(controls)
      setRetryStop(false)
    } catch (error) {
      setRetryStop(session.needsStop)
      const body = error instanceof AxiosError ? error.response?.data : undefined
      const message = (typeof body === "string" && !body.trimStart().startsWith("<") ? body : body?.message || body?.detail)
        || (error instanceof Error ? error.message : "Voice request failed.")
      toast.error(session.needsStop ? message + " Select Stop to retry cleanup." : message)
    } finally {
      busy.current = false
      setLoading(false)
    }
  }

  return (
    <Card className="w-[350px]">
      <CardHeader>
        <CardTitle>Dify & Agora Conversational AI Agent</CardTitle>
        <CardDescription>
          <>
          <div className="text-sm text-muted-foreground">
            Talk to Dify, with your voice.
          </div>
          <div className="text-xs text-muted-foreground">
            {session.agentId || "Not connected"}
          </div>
          </>
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="grid w-full items-center gap-4">
          <div className="flex flex-col space-y-1.5">
            <Label htmlFor="name">Agent Channel</Label>
            <Input id="name" value={channelName} readOnly />
          </div>
          <div className="flex flex-col space-y-1.5">
            <Label htmlFor="demo-key">Demo access key</Label>
            <Input id="demo-key" type="password" autoComplete="off" value={demoKey}
              onChange={event => setDemoKey(event.target.value)} disabled={loading || (session.needsStop && !retryStop)} />
          </div>
          <div className="flex flex-col space-y-1.5">
            <MicrophoneBlock audioTrack={audioTrack} />
          </div>
        </div>
      </CardContent>
      <CardFooter className="flex justify-between">
        {
          loading ? (
            <Button disabled>
              <Loader2 className="animate-spin" />
              Please wait
            </Button>
          ) : session.needsStop ? (
            <Button onClick={onClick} variant="destructive">
              Stop
              <RemoteAudio audioTrack={remoteuser?.audioTrack} />
            </Button>
          ) : (
            <Button onClick={onClick} disabled={!demoKey}>
              Talk
            </Button>
          )
        }
      </CardFooter>
    </Card>
  )
}

