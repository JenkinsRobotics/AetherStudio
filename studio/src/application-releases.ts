export type Package = { release: string; sha256: string; source: { branch: string; commit: string }; worker: boolean; downloads: boolean };
export type AppRelease = { app: string; current: string; baseline: string; installed: string[]; available: Package[] };
export type Catalog = { enabled: boolean; apps?: AppRelease[] };
export function releaseNumber(version: string): bigint {
  return /^alpha-0\.1\.[1-9][0-9]*$/.test(version) ? BigInt(version.split(".").at(-1)!) : 0n;
}
export function nextRelease(app: AppRelease): Package | undefined {
  const high = app.installed.reduce((value, version) => releaseNumber(version) > value ? releaseNumber(version) : value, 0n);
  return app.available.filter(item => releaseNumber(item.release) > high)
    .sort((a, b) => releaseNumber(a.release) > releaseNumber(b.release) ? -1 : 1)[0];
}
