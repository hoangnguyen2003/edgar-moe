import { CRON, createPrivateForwardScheduler } from "./private-forward-scheduler-v3.mjs";

export const SCOPE_ID = "issue156-20261221";
export const PROBE_DATE = "2027-01-05";
export const DATES = Object.freeze(["2027-01-06", "2027-01-07", "2027-01-08"]);
export { CRON };

export default createPrivateForwardScheduler({
  scopeId: SCOPE_ID,
  probeDate: PROBE_DATE,
  forecastDates: DATES,
});
