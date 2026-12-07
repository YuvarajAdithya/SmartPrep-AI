import { Component, useEffect, useState, type ReactNode } from "react";
import { loadHealth, type Health } from "./api";

export function Panel({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <section className="panel">
      <h2>{title}</h2>
      {children}
    </section>
  );
}

export function ThemePicker() {
  const [theme, setTheme] = useState(() => {
    try {
      const saved = localStorage.getItem("smartprep.theme");
      if (saved === "light" || saved === "dark") return saved;
    } catch {
      /* Storage is optional. */
    }
    return "system";
  });
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("smartprep.theme", theme);
    } catch {
      /* Session preference still applies. */
    }
  }, [theme]);
  return (
    <label className="theme">
      Theme{" "}
      <select value={theme} onChange={(e) => setTheme(e.target.value)}>
        <option value="system">System</option>
        <option value="light">Light</option>
        <option value="dark">Dark</option>
      </select>
    </label>
  );
}

export function ServicePanel() {
  const [health, setHealth] = useState<Health | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 7000);
    loadHealth(controller.signal)
      .then((result) => {
        if (active) setHealth(result);
      })
      .finally(() => window.clearTimeout(timer));
    return () => {
      active = false;
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [attempt]);
  const rows = [
    ["Flask API", health?.api],
    ["MySQL schema", health?.database],
    ["Redis queue", health?.redis],
  ];
  return (
    <Panel title="Local services">
      <div role="status">
        <dl>
          {rows.map(([name, value]) => (
            <div className="service" key={name}>
              <dt>{name}</dt>
              <dd>{value ?? "checking"}</dd>
            </div>
          ))}
        </dl>
        {health &&
          rows.some(
            ([, value]) => value === "offline" || value === "unavailable",
          ) && <p>Start the local services, then check again.</p>}
      </div>
      <button
        type="button"
        disabled={!health}
        onClick={() => {
          setHealth(null);
          setAttempt((n) => n + 1);
        }}
      >
        Check services again
      </button>
    </Panel>
  );
}

export class ErrorBoundary extends Component<
  { children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    if (this.state.failed)
      return (
        <main className="panel">
          <h1>Workspace could not open</h1>
          <p>Reload the page to try again.</p>
          <button onClick={() => window.location.reload()}>
            Reload workspace
          </button>
        </main>
      );
    return this.props.children;
  }
}
