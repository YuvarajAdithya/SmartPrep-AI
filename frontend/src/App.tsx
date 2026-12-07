import { useEffect, useState } from "react";
import { loadHealth, type Health } from "./api";
import { stages } from "./roadmap";

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 7000);
    loadHealth(controller.signal)
      .then((result) => {
        if (active) setHealth(result);
      })
      .finally(() => window.clearTimeout(timeout));
    return () => {
      active = false;
      controller.abort();
      window.clearTimeout(timeout);
    };
  }, [refresh]);

  return (
    <>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <header>
        <a href="#main" className="brand">
          <span className="mark">S</span> SmartPrep <b>AI</b>
        </a>
        <nav aria-label="Main">
          <a href="#foundation">Foundation</a>
          <a href="#roadmap">Roadmap</a>
        </nav>
        <span className="local">● Local first</span>
      </header>
      <main id="main">
        <section className="hero">
          <div>
            <p className="eyebrow">YOUR LEARNING JOURNEY, BUILT WITH CARE</p>
            <h1>
              A stronger foundation.
              <br />
              <em>A smarter way to learn.</em>
            </h1>
            <p className="intro">
              Programming, verified DSA practice, and a personal AI mentor.
              Built to run locally, with your learning at the centre.
            </p>
            <a className="primary" href="#roadmap">
              Explore the 15-stage plan <span aria-hidden="true">↗</span>
            </a>
            <p className="note">
              Stage 1 · Foundation under review · Accounts arrive in Stage 3
            </p>
          </div>
          <aside className="status" aria-label="Local services">
            <div className="status-title">
              <span className="eyebrow">WORKSPACE STATUS</span>
              <span className="pill">Stage 01</span>
            </div>
            <h2>Connected to your machine.</h2>
            <p>Live checks. No simulated results.</p>
            <dl aria-live="polite" aria-atomic="true">
              <div>
                <dt>Flask API</dt>
                <dd data-ok={health?.api === "online"}>
                  {health?.api ?? "checking"}
                </dd>
              </div>
              <div>
                <dt>MySQL schema</dt>
                <dd data-ok={health?.database === "ready"}>
                  {health?.database ?? "checking"}
                </dd>
              </div>
              <div>
                <dt>Redis queue</dt>
                <dd data-ok={health?.redis === "ready"}>
                  {health?.redis ?? "checking"}
                </dd>
              </div>
            </dl>
            <button
              onClick={() => {
                setHealth(null);
                setRefresh((value) => value + 1);
              }}
            >
              Check services again
            </button>
            <p className="small">
              Ollama is optional. Code execution stays disabled until isolation
              is verified.
            </p>
          </aside>
        </section>
        <section id="foundation" aria-labelledby="foundation-title">
          <div className="section-heading">
            <div>
              <p className="eyebrow">THE FOUNDATION</p>
              <h2 id="foundation-title">
                Three principles. One learning platform.
              </h2>
            </div>
            <span>₹0 paid services required</span>
          </div>
          <div className="cards">
            <article>
              <span className="number">01 / TRUSTED CONTENT</span>
              <h3>Verified DSA</h3>
              <p>
                Curated sources, clear attribution, and authorized problem
                content. External progress stays separate from judged
                submissions.
              </p>
              <span className="stage">Planned · Stage 6</span>
            </article>
            <article>
              <span className="number">02 / PERSONAL GUIDANCE</span>
              <h3>Local AI mentor</h3>
              <p>
                Progressive hints and explanations from a local model. Learning
                evidence informs guidance, with your consent.
              </p>
              <span className="stage">Planned · Stages 9–10</span>
            </article>
            <article>
              <span className="number">03 / DELIBERATE PRACTICE</span>
              <h3>Adaptive practice</h3>
              <p>
                Targeted exercises validated against reference solutions and
                test cases before they reach a student.
              </p>
              <span className="stage">Planned · Stage 11</span>
            </article>
          </div>
        </section>
        <section id="roadmap" aria-labelledby="roadmap-title">
          <div className="section-heading">
            <div>
              <p className="eyebrow">BUILD → TEST → REVIEW → APPROVE</p>
              <h2 id="roadmap-title">The full journey, one stage at a time.</h2>
            </div>
          </div>
          <ol className="roadmap">
            {stages.map((stage, index) => (
              <li key={stage} aria-current={index === 0 ? "step" : undefined}>
                <span className="step">
                  {String(index + 1).padStart(2, "0")}
                </span>
                <span>{stage}</span>
                <small>{index === 0 ? "Under review" : "Planned"}</small>
              </li>
            ))}
          </ol>
        </section>
      </main>
      <footer>
        <span>SmartPrep AI · Learn with understanding.</span>
        <span>Python / C++ / Java</span>
      </footer>
    </>
  );
}
