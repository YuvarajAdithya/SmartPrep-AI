import { afterEach, describe, expect, it, vi } from "vitest";
import { loadHealth } from "./api";

afterEach(() => vi.unstubAllGlobals());
describe("real service status contract", () => {
  it("reports healthy dependencies", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValueOnce(
          new Response(
            JSON.stringify({ status: "ok", service: "smartprep-api" }),
          ),
        )
        .mockResolvedValueOnce(
          new Response(
            JSON.stringify({ checks: { database: "ready", redis: "ready" } }),
          ),
        ),
    );
    expect(await loadHealth(new AbortController().signal)).toEqual({
      api: "online",
      database: "ready",
      redis: "ready",
    });
  });
  it("preserves a partial readiness failure", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValueOnce(
          new Response(
            JSON.stringify({ status: "ok", service: "smartprep-api" }),
          ),
        )
        .mockResolvedValueOnce(
          new Response(
            JSON.stringify({
              checks: { database: "unavailable", redis: "ready" },
            }),
            { status: 503 },
          ),
        ),
    );
    expect(await loadHealth(new AbortController().signal)).toEqual({
      api: "online",
      database: "unavailable",
      redis: "ready",
    });
  });
  it("does not treat HTML or network failure as healthy", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValueOnce(new Response("<html>proxy error</html>"))
        .mockRejectedValueOnce(new Error("offline")),
    );
    expect(await loadHealth(new AbortController().signal)).toEqual({
      api: "offline",
      database: "unavailable",
      redis: "unavailable",
    });
  });
  it("does not accept healthy-looking payloads on a server error", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockRejectedValueOnce(new Error("offline"))
        .mockResolvedValueOnce(
          new Response(
            JSON.stringify({ checks: { database: "ready", redis: "ready" } }),
            { status: 500 },
          ),
        ),
    );
    expect((await loadHealth(new AbortController().signal)).database).toBe(
      "unavailable",
    );
  });
});
