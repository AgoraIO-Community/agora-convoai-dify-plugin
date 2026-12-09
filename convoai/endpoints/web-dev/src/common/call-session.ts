type Controls = {
  startAgent(): Promise<string>
  stopAgent(id: string): Promise<void>
  joinRTC(): Promise<void>
  leaveRTC(): Promise<void>
}

export class CallSession {
  agentId = ""
  rtcPending = false

  get needsStop() {
    return Boolean(this.agentId || this.rtcPending)
  }

  async start(controls: Controls) {
    this.rtcPending = true
    try {
      await controls.joinRTC()
      this.agentId = await controls.startAgent()
      if (!this.agentId) throw new Error("Agora did not return an agent ID.")
    } catch (error) {
      await this.stop(controls)
      throw error
    }
  }

  async stop(controls: Controls) {
    const releaseRTC = async () => {
      if (this.rtcPending) {
        await controls.leaveRTC()
        this.rtcPending = false
      }
    }
    const releaseAgent = async () => {
      if (this.agentId) {
        await controls.stopAgent(this.agentId)
        this.agentId = ""
      }
    }
    const results = await Promise.allSettled([releaseRTC(), releaseAgent()])
    for (const result of results) {
      if (result.status === "rejected") throw result.reason
    }
  }
}
