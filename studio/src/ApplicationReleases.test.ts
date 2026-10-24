import { describe, it, expect } from "vitest";
import { releaseNumber, nextRelease } from "./application-releases";
describe("independent alpha releases", () => {
  it("orders indices numerically and never reuses an installed version after rollback", () => {
    const available = [2, 10, 9].map(n => ({ release: `alpha-0.1.${n}`, sha256: "a", source: { branch: "alpha-0.1", commit: "a" }, worker: false, downloads: false }));
    const app = { app: "cad", current: "alpha-0.1.2", baseline: "bundled-abc", installed: ["alpha-0.1.2", "alpha-0.1.9"], available };
    expect(nextRelease(app)?.release).toBe("alpha-0.1.10");
    expect(nextRelease({ ...app, installed: [...app.installed, "alpha-0.1.10"] })).toBeUndefined();
    expect(releaseNumber("alpha-0.1.01")).toBe(0n);
  });
});
