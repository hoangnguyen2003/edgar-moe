/** Worker entry point factory for a newly reviewed, finite #156 scope. */
import { runScheduledDispatch, validateSchedulerConfig } from "./cloudflare-forward-scheduler.mjs";

export const CRON = "17 7 * * TUE-SAT";
const WORKFLOW = "forward-private-scheduler.yml";
const MINUTE = 60_000;
const MAX_REPORTED_OFFSET = 5 * MINUTE;
const MAX_DISPATCH_AGE = 90 * MINUTE;

function scheduledSlot(date, mode) {
  if (typeof date !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(date)) {
    throw new Error("Private schedule date refused");
  }
  const stamp = date + "T07:17:00.000Z";
  const time = Date.parse(stamp);
  const weekday = new Date(time).getUTCDay();
  if (!Number.isFinite(time) || new Date(time).toISOString() !== stamp || weekday < 2) {
    throw new Error("Private schedule date refused");
  }
  return {time, stamp, mode};
}

export function createPrivateForwardScheduler({scopeId, probeDate, forecastDates}) {
  if (typeof scopeId !== "string" || !/^issue156-\d{8}$/.test(scopeId) ||
      !Array.isArray(forecastDates) || forecastDates.length !== 3) {
    throw new Error("Private schedule scope refused");
  }
  const slots = [
    scheduledSlot(probeDate, "delivery_probe"),
    ...forecastDates.map(date => scheduledSlot(date, "forecast")),
  ];
  if (slots.some((slot, index) => index && slot.time <= slots[index - 1].time)) {
    throw new Error("Private schedule scope refused");
  }

  async function dispatch(controller, env, now = Date.now()) {
    const reported = controller.scheduledTime;
    if (!Number.isSafeInteger(reported)) throw new Error("Missing provider scheduled time");
    const slot = slots.find(({time}) => time <= reported && reported - time < MAX_REPORTED_OFFSET);
    if (!slot) {
      return {status: "skipped", reason: "outside_private_window"};
    }
    if (controller.cron !== CRON || !Number.isSafeInteger(now) ||
        now < reported || now - slot.time > MAX_DISPATCH_AGE) {
      throw new Error("Private schedule outside freshness boundary");
    }
    const config = validateSchedulerConfig(env);
    const secret = env.SCHEDULER_SIGNATURE_KEY;
    if (config.workflow !== WORKFLOW || config.ref !== "main" || config.device !== "cpu" ||
        config.repository !== "hoangnguyen2003/edgar-moe" || !/^[a-f0-9]{64}$/.test(secret ?? "")) {
      throw new Error("Private scheduler configuration refused");
    }
    const bytes = new TextEncoder();
    const key = await crypto.subtle.importKey(
      "raw", bytes.encode(secret), {name: "HMAC", hash: "SHA-256"}, false, ["sign"],
    );
    const message = ["issue156-private-v2", scopeId, slot.mode, slot.stamp, CRON, "main", "cpu", WORKFLOW].join("\n");
    const signed = await crypto.subtle.sign("HMAC", key, bytes.encode(message));
    const signature = Array.from(new Uint8Array(signed), byte => byte.toString(16).padStart(2, "0")).join("");
    return runScheduledDispatch(env, controller.cron, {
      device: "cpu", mode: slot.mode, scheduled_at: slot.stamp, signature,
    });
  }

  return {
    dispatch,
    async scheduled(controller, env, context) {
      context.waitUntil(dispatch(controller, env));
    },
    async fetch() {
      return new Response("Not found", {status: 404});
    },
  };
}
