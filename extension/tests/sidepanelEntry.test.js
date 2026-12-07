// @vitest-environment jsdom
// The panel entry point (sidepanel.js) wires the real runtime bridge into initSidePanel. It has no exports, so the
// test imports it for its side effect with a stubbed chrome.runtime and the real panel markup.
import { describe, it, expect, vi, afterEach } from "vitest";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const html = readFileSync(join(here, "..", "sidepanel", "sidepanel.html"), "utf8");

afterEach(() => {
  delete globalThis.chrome;
  vi.resetModules();
});

describe("sidepanel.js entry point (REQ-F04)", () => {
  it("asks the service worker for health through chrome.runtime and shows the result", async () => {
    document.body.innerHTML = new DOMParser().parseFromString(html, "text/html").body.innerHTML;
    const sendMessage = vi.fn().mockResolvedValue({ ok: true, healthy: true });
    globalThis.chrome = { runtime: { sendMessage } };

    await import("../sidepanel/sidepanel.js");

    await vi.waitFor(() => expect(document.getElementById("server-status").textContent).toBe("Server: connected"));
    expect(sendMessage).toHaveBeenCalledWith({ type: "health" });
  });
});
