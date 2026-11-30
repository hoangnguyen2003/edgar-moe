import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import test from "node:test";
import { CRON, createPrivateForwardScheduler } from "./private-forward-scheduler-v3.mjs";

const scope = {
  scopeId: "issue156-20261114",
  probeDate: "2026-11-17",
  forecastDates: ["2026-11-18", "2026-11-19", "2026-11-20"],
};
const env = {
  GITHUB_TOKEN: "test-never-log-this-token",
  GITHUB_REPOSITORY: "hoangnguyen2003/edgar-moe",
  GITHUB_WORKFLOW: "forward-private-scheduler.yml",
  GITHUB_REF: "main",
  GITHUB_DEVICE: "cpu",
  SCHEDULER_SIGNATURE_KEY: "12".repeat(32),
};
const scheduler = createPrivateForwardScheduler(scope);
const forecast = "2026-11-18T07:17:00.000Z";
const nominal = Date.parse(forecast);
const event = (reported, cron = CRON) => ({cron, scheduledTime: reported});

test("provider seconds do not change the signed slot or the probe mode", async (t) => {
  const calls = [];
  let callbackTime;
  t.mock.method(Date, "now", () => callbackTime);
  t.mock.method(globalThis, "fetch", async (url, options) => {
    calls.push({url: String(url), options});
    if (options.method === "GET") return Response.json({workflow_runs: []});
    return new Response(null, {status: 204});
  });

  for (const [stamp, mode, offset] of [
    [forecast, "forecast", 0],
    [forecast, "forecast", 20_000],
    [forecast, "forecast", 299_999],
    ["2026-11-17T07:17:00.000Z", "delivery_probe", 20_000],
  ]) {
    const reported = Date.parse(stamp) + offset;
    callbackTime = reported + 1;
    let dispatch;
    await scheduler.scheduled(event(reported), env, {
      waitUntil(promise) { dispatch = promise; },
    });
    assert.equal((await dispatch).status, "dispatched");
    const payload = JSON.parse(calls.at(-1).options.body);
    const message = ["issue156-private-v2", scope.scopeId, mode, stamp, CRON, "main", "cpu", env.GITHUB_WORKFLOW].join("\n");
    const signature = createHmac("sha256", env.SCHEDULER_SIGNATURE_KEY).update(message).digest("hex");
    assert.deepEqual(payload, {
      ref: "main", inputs: {device: "cpu", mode, scheduled_at: stamp, signature},
    });
  }
  assert.equal(calls.length, 8);
  assert(calls.every(call => call.url.startsWith(
    "https://api.github.com/repos/hoangnguyen2003/edgar-moe/actions/workflows/forward-private-scheduler.yml/",
  )));
});

test("times outside the reviewed slot and offset never read credentials", async () => {
  const noCredentials = new Proxy({}, {get: () => assert.fail("Unexpected credential access")});
  for (const reported of [
    nominal - 1, nominal + 300_000,
    Date.parse("2026-11-11T07:17:20.000Z"),
    Date.parse("2026-11-21T07:17:20.000Z"),
  ]) {
    assert.deepEqual(await scheduler.dispatch(event(reported), noCredentials, reported), {
      status: "skipped", reason: "outside_private_window",
    });
  }
});

test("wrong Cron, future events and stale canonical slots are refused", async () => {
  const reported = nominal + 20_000;
  const noCredentials = new Proxy({}, {get: () => assert.fail("Unexpected credential access")});
  await assert.rejects(scheduler.dispatch(event(reported, "* * * * *"), noCredentials, reported), /freshness/);
  await assert.rejects(scheduler.dispatch(event(reported), noCredentials, reported - 1), /freshness/);
  await assert.rejects(scheduler.dispatch(event(reported), noCredentials, nominal + 90 * 60_000 + 1), /freshness/);
  assert.equal((await scheduler.fetch()).status, 404);
});

test("scope dates must be real permitted weekdays in strictly increasing order", () => {
  for (const override of [
    {scopeId: "unexpected"},
    {probeDate: "2026-02-30"},
    {probeDate: "2026-11-16"},
    {probeDate: forecast.slice(0, 10)},
    {forecastDates: [...scope.forecastDates].reverse()},
    {forecastDates: scope.forecastDates.slice(0, 2)},
  ]) {
    assert.throws(() => createPrivateForwardScheduler({...scope, ...override}), /Private schedule/);
  }
});
