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

test("RTC publishes before the greeting, then stop releases both resources", async () => {
  const { session, controls, calls } = fixture()
  await session.start(controls)
  assert.equal(session.agentId, "a1")
  await session.stop(controls)
  assert.deepEqual(calls, ["join", "start", "leave", "stop a1"])
  assert.equal(session.needsStop, false)
})

test("a failed RTC setup never starts the agent and cleans up the client", async () => {
  const { session, controls, calls } = fixture()
  controls.joinRTC = async () => { throw Error("setup") }
  await assert.rejects(session.start(controls), /setup/)
  assert.deepEqual(calls, ["leave"])
  assert.equal(session.needsStop, false)
})

test("a failed Agora start releases the joined microphone", async () => {
  const { session, controls, calls } = fixture()
  controls.startAgent = async () => { throw Error("start") }
  await assert.rejects(session.start(controls), /start/)
  assert.deepEqual(calls, ["join", "leave"])
  assert.equal(session.needsStop, false)
})

test("failed remote cleanup retains the agent ID for a stop retry", async () => {
  const { session, controls, calls } = fixture()
  await session.start(controls)
  const stop = controls.stopAgent
  controls.stopAgent = async () => { throw Error("stop") }
  await assert.rejects(session.stop(controls), /stop/)
  assert.equal(session.agentId, "a1")
  controls.stopAgent = stop
  await session.stop(controls)
  assert.deepEqual(calls, ["join", "start", "leave", "stop a1"])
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
  assert.deepEqual(calls, ["join", "start", "stop a1", "leave"])
  assert.equal(session.needsStop, false)
})
