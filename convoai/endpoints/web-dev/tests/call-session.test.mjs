import assert from "node:assert/strict"
import test from "node:test"
import { CallSession } from "../src/common/call-session.ts"

function fixture() {
  const calls = []
  const controls = {
    async startAgent() { calls.push("start"); return "a1" },
    async stopAgent(id) { calls.push("stop " + id) },
    async joinRTC() { calls.push("join") },
    async leaveRTC() { calls.push("leave") },
  }
  return { session: new CallSession(), controls, calls }
}

test("normal start and stop release both resources", async () => {
  const { session, controls, calls } = fixture()
  await session.start(controls)
  assert.equal(session.agentId, "a1")
  await session.stop(controls)
  assert.deepEqual(calls, ["start", "join", "leave", "stop a1"])
  assert.equal(session.needsStop, false)
})

test("configuration error never opens the microphone", async () => {
  const { session, controls, calls } = fixture()
  controls.startAgent = async () => { throw Error("configuration") }
  await assert.rejects(session.start(controls), /configuration/)
  assert.deepEqual(calls, [])
  assert.equal(session.needsStop, false)
})

test("a failed RTC join or publish releases the microphone and stops the agent", async () => {
  const { session, controls, calls } = fixture()
  controls.joinRTC = async () => { throw Error("mic") }
  await assert.rejects(session.start(controls), /mic/)
  assert.deepEqual(calls, ["start", "leave", "stop a1"])
  assert.equal(session.needsStop, false)
})

test("failed remote cleanup retains the agent ID for a stop retry", async () => {
  const { session, controls, calls } = fixture()
  controls.joinRTC = async () => { throw Error("join") }
  const stop = controls.stopAgent
  controls.stopAgent = async () => { throw Error("stop") }
  await assert.rejects(session.start(controls), /stop/)
  assert.equal(session.agentId, "a1")
  controls.stopAgent = stop
  await session.stop(controls)
  assert.deepEqual(calls, ["start", "leave", "stop a1"])
  assert.equal(session.needsStop, false)
})

test("failed RTC cleanup can be retried without stopping the same agent twice", async () => {
  const { session, controls, calls } = fixture()
  await session.start(controls)
  const leave = controls.leaveRTC
  controls.leaveRTC = async () => { throw Error("leave") }
  await assert.rejects(session.stop(controls), /leave/)
  assert.equal(session.agentId, "")
  assert.equal(session.needsStop, true)
  controls.leaveRTC = leave
  await session.stop(controls)
  assert.deepEqual(calls, ["start", "join", "stop a1", "leave"])
  assert.equal(session.needsStop, false)
})
