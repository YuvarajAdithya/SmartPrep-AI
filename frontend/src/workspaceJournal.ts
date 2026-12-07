type Recovery = { code: string; revision: number };
const PREFIX = "smartprep.stage7.draft:";

export function journalKey(owner: string, path: string) {
  return PREFIX + owner + path;
}

export function readJournal(key: string): Recovery | null {
  try {
    const value = JSON.parse(sessionStorage.getItem(key) ?? "null");
    return value &&
      typeof value.code === "string" &&
      Number.isSafeInteger(value.revision) &&
      value.revision >= 0
      ? value
      : null;
  } catch {
    return null;
  }
}

export function writeJournal(key: string, value: Recovery | null) {
  try {
    if (value) sessionStorage.setItem(key, JSON.stringify(value));
    else sessionStorage.removeItem(key);
  } catch {
    // Server autosave still works if browser storage is unavailable.
  }
}

export function clearWorkspaceJournals() {
  try {
    for (const key of Object.keys(sessionStorage)) {
      if (key.startsWith(PREFIX)) sessionStorage.removeItem(key);
    }
  } catch {
    // Browser storage may be disabled.
  }
}
