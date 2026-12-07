export type Health = {
  api: "online" | "offline";
  database: string;
  redis: string;
};

export async function loadHealth(signal: AbortSignal): Promise<Health> {
  const options = { signal, credentials: "same-origin" as const };
  const [live, ready] = await Promise.allSettled([
    fetch("/api/v1/health/live", options),
    fetch("/api/v1/health/ready", options),
  ]);
  let api: Health["api"] = "offline";
  if (live.status === "fulfilled" && live.value.ok) {
    try {
      const data = await live.value.json();
      if (data.status === "ok" && data.service === "smartprep-api")
        api = "online";
    } catch {
      /* A proxy HTML page is not an API response. */
    }
  }
  let database = "unavailable";
  let redis = "unavailable";
  if (ready.status === "fulfilled" && [200, 503].includes(ready.value.status)) {
    try {
      const data = await ready.value.json();
      database = data.checks?.database === "ready" ? "ready" : "unavailable";
      redis = data.checks?.redis === "ready" ? "ready" : "unavailable";
    } catch {
      /* Keep honest unavailable status for invalid responses. */
    }
  }
  return { api, database, redis };
}
