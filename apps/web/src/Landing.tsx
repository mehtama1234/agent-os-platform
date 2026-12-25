import { useEffect, useState } from "react";
import { Button } from "./signal-desk-ui/src/components/Button";
import landingContent from "./generated/landing-content.json";
import { LandingVisuals } from "./LandingVisuals";
import "./landing.css";

const landingSections = landingContent.sections;

const products = [
  {
    id: "forgeproof",
    name: "ForgeProof",
    eyebrow: "Software verification",
    headline: "Make every change prove itself.",
    description:
      "Turn a requested code change into a bounded plan, locked regression checks, and a reviewable proof bundle.",
    capabilities: ["Isolated repair runs", "Locked regression tests", "Verifier-backed proof bundles"],
    mark: "F",
  },
  {
    id: "vaultops",
    name: "VaultOps",
    eyebrow: "Operations control",
    headline: "Keep consequential actions under review.",
    description:
      "Reconcile operational evidence, enforce policy caps, and route sensitive writes through an explicit approval step.",
    capabilities: ["Shadow and pilot workflows", "Policy-bounded write review", "Recovery and audit history"],
    mark: "V",
  },
  {
    id: "citedesk",
    name: "CiteDesk",
    eyebrow: "Evidence review",
    headline: "Trace an answer back to its sources.",
    description:
      "Review source-linked claims, inspect evidence dossiers, and keep authorization attached to each governed operation.",
    capabilities: ["Source-grounded review", "Policy provenance", "Protected evidence dossiers"],
    mark: "C",
  },
  {
    id: "scottystudio",
    name: "ScottyStudio",
    eyebrow: "Evaluation and training",
    headline: "Improve models from measured outcomes.",
    description:
      "Inspect judge calibration, capture exact word-piece training history, and compare candidate changes against a measured baseline.",
    capabilities: ["Judge calibration", "Exact word-piece history capture", "Live and offline quality checks"],
    mark: "S",
  },
];

function ThemeToggle() {
  const [dark, setDark] = useState(() =>
    localStorage.theme
      ? localStorage.theme === "dark"
      : matchMedia("(prefers-color-scheme: dark)").matches,
  );
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "research-dark" : "research-light";
    localStorage.theme = dark ? "dark" : "light";
  }, [dark]);
  return (
    <Button variant="quiet" size="sm" onClick={() => setDark(!dark)} aria-label="Toggle theme">
      {dark ? "Light theme" : "Dark theme"}
    </Button>
  );
}

function ProductPage({ id }: { id: string }) {
  const product = products.find((item) => item.id === id);
  useEffect(() => {
    document.title = product ? `${product.name} · Agent OS` : "Agent OS · Evidence-first agent systems";
  }, [product]);
  if (!product) return <LandingPage />;
  return (
    <>
      <header className="landing-header">
        <a className="landing-brand" href="/" aria-label="Agent OS home"><i>∷</i> Agent OS</a>
        <nav aria-label="Main navigation">
          <a href="/#products">Products</a>
          <a href="/library">Library</a>
          <a href="/guide">Drawing Set</a>
          <a href="/workspace">Workspace</a>
        </nav>
        <ThemeToggle />
      </header>
      <main className="product-landing">
        <a className="back-link" href="/#products">← All products</a>
        <div className="product-hero">
          <div className="product-mark" aria-hidden="true">{product.mark}</div>
          <div>
            <p className="eyebrow">{product.eyebrow}</p>
            <h1>{product.headline}</h1>
            <p className="landing-lede">{product.description}</p>
            <div className="landing-actions">
              <a className="button-link" href={`/workspace?product=${product.id}`}>Open {product.name}</a>
              <a className="text-link" href="/workspace">View the platform workspace</a>
            </div>
          </div>
        </div>
        <section className="product-capabilities" aria-labelledby="capabilities-title">
          <p className="eyebrow">In the workspace</p>
          <h2 id="capabilities-title">A governed path from task to evidence</h2>
          <div className="capability-grid">
            {product.capabilities.map((capability) => (
              <article className="capability-card" key={capability}>
                <span>Verified step</span>
                <h3>{capability}</h3>
              </article>
            ))}
          </div>
          <p className="landing-note">Access and actions depend on the signed-in tenant, configured policy, and available evidence.</p>
        </section>
      </main>
      <LandingFooter />
    </>
  );
}

const researchSurfaces = [
  {
    mark: "M",
    category: "Plain-Language Study Guides",
    title: "Plain-Language Course Studio",
    headline: "Everyday words first, formal proofs second.",
    description:
      "Browse source-verified plain-language study briefs across CMU 11-768, Stanford CS146S, CS329A, CS329Z, and Google Cloud Advent of Agents.",
    href: "/library?tab=briefs",
    cta: "Open Plain-Language Course Studio",
    ariaLabel: "Open Course MML Studio",
  },
  {
    mark: "A",
    category: "Research, Labs & Industry",
    title: "3-Lens Frontier Atlas",
    headline: "Triangulate academia, frontier labs, and industry.",
    description:
      "Inspect source-verified trends and cross-course briefs mapped across the fundamental limits of autonomous software with interactive topic filtering.",
    href: "/library?tab=atlas",
    cta: "Open 3-Lens Frontier Atlas",
    ariaLabel: "Open 3-Lens Frontier Atlas",
  },
  {
    mark: "L",
    category: "Interactive Math Checks",
    title: "Zero-GPU Lab Playground",
    headline: "Test the math before burning compute budgets.",
    description:
      "Run interactive browser simulators for saved prompt math, 5-in-a-row reliability, false-pass ceilings, parallel training queues, and stuck-retry loops.",
    href: "/library?tab=playground",
    cta: "Launch Lab Playground",
    ariaLabel: "Launch Lab Playground",
  },
  {
    mark: "S",
    category: "Live Scale Evidence",
    title: "Drawing Set (/guide)",
    headline: "Trace workload economics down to the hardware.",
    description:
      "Inspect live scale models, speed and capacity limits, and verified runtime evidence directly from the live platform.",
    href: "/guide",
    cta: "Open Drawing Set",
    ariaLabel: "Open Drawing Set",
  },
];

const startHereCards = landingSections.first_principles.cards.map((card) => ({
  step: card.label || "First Principle",
  title: card.title,
  body: card.body,
}));

const pressKitItems = [
  {
    mark: "K",
    category: "Conference Keynote · System Design & SOTA",
    title: "Platform Architecture, Modular Blocks & 2026–2030 Field Trends",
    headline: "How eight reusable building blocks power governed agents — and where the field is headed.",
    description:
      "Conference-ready Sense-to-Silicon keynote with handcrafted architecture schematics, product composition matrix, silicon stack, and 6 trends × 18 subtrends.",
    href: "/exports/agent-os-platform-architecture-sota-keynote.html",
    cta: "Open Architecture & SOTA Keynote",
  },
  {
    mark: "D",
    category: "Companion Architecture Whitepaper",
    title: "Agent OS System Design, Reusable Modules & State of the Field",
    headline: "Deep plain-English system design paired with macro trends and disproof tests.",
    description:
      "Standalone cream-and-coffee technical whitepaper compiled directly from docs/PLATFORM-ARCHITECTURE-SOTA-WHITEPAPER.md with inline handcrafted diagrams.",
    href: "/exports/agent-os-platform-architecture-sota-whitepaper.html",
    cta: "Read Architecture Whitepaper",
  },
  {
    mark: "W",
    category: "Flagship Field Guide Whitepaper",
    title: "How Autonomous Software Agents Actually Work",
    headline: "Why fluent AI demos break on real work — and the hard limits that fix them.",
    description:
      "Cream-and-coffee editorial whitepaper with handcrafted hardware diagrams, charts, and plain-English explanations across every agent systems discipline.",
    href: "/exports/all-9-fields-whitepaper.html",
    cta: "Read Field Guide Whitepaper",
  },
  {
    mark: "P",
    category: "State of the Field, Startups & Patents Keynote",
    title: "Where Autonomous Agents Are Headed",
    headline: "Where startups crowd, where U.S. patents pile up, and where open ground remains.",
    description:
      "Standalone keynote mapping active startups, 2023–2026 U.S. patent crowding, silicon splits, and defensible systems opportunities.",
    href: "/exports/agent-os-state-of-field-startups-patents-deck.html",
    cta: "Open Market & Patents Keynote",
  },
  {
    mark: "I",
    category: "Investor Pitch Deck",
    title: "Proof-Carrying Agent Systems Replace Fragile Chat Demos",
    headline: "Why multi-step agents break and how evidence-first workspaces compound.",
    description:
      "Standalone cream-and-coffee investor deck covering the reliability cliff, shared safety core, open verification wedge, and enterprise rollout.",
    href: "/exports/agent-os-investor-deck.html",
    cta: "Open Investor Deck",
  },
  {
    mark: "E",
    category: "Enterprise Rollout Deck",
    title: "Deploy AI Agents Your Security Teams Can Audit End to End",
    headline: "Roll out governed agents from read-only shadowing to hard-capped writes.",
    description:
      "Plain-English architecture briefing on locked sandboxes, balanced grader audits, policy caps, and SHA-256 replay trails.",
    href: "/exports/agent-os-enterprise-deck.html",
    cta: "Open Enterprise Deck",
  },
  {
    mark: "X",
    category: "Executive Whitepaper",
    title: "Why Automated Assistants Need Hard Limits and Human Sign-Off",
    headline: "How finance, code, research, and audits share one safety core.",
    description:
      "Plain-language executive whitepaper compiled directly from docs/EXECUTIVE-WHITEPAPER.md covering live guarantees, field boundaries, and disproof tests.",
    href: "/exports/agent-os-executive-whitepaper.html",
    cta: "Read Executive Whitepaper",
  },
  {
    mark: "B",
    category: "Executive Briefing Deck",
    title: "Speed Without Proof Turns Small Mistakes Into Silent Outages",
    headline: "Six concise visual slides for board and leadership reviews.",
    description:
      "Standalone briefing deck compiled directly from docs/EXECUTIVE-DECK.md with handcrafted reliability, governance, and pilot rollout charts.",
    href: "/exports/agent-os-executive-deck.html",
    cta: "Open Executive Deck",
  },
  {
    mark: "T",
    category: "Technical Conference Deck",
    title: "From Clever Prompts to Proof-Carrying Agent Systems",
    headline: "From course theory and reliability math to live platform proof.",
    description:
      "Conference deck pairing formal failure boundaries and zero-GPU experiments with the running Agent OS architecture.",
    href: "/exports/cmu-11768-conference-deck.html",
    cta: "Open Conference Deck",
  },
  {
    mark: "G",
    category: "Technical Course Whitepaper",
    title: "A Plain-English Guide to Reliable AI Agents (CMU 11-768)",
    headline: "Permanent engineering laws that survive every model upgrade.",
    description:
      "Complete plain-English technical whitepaper explaining agent loops, frozen prompt math, locked grading boxes, and human-centered review.",
    href: "/exports/cmu-11768-whitepaper.html",
    cta: "Read Course Whitepaper",
  },
];

const deploymentTiers = [
  {
    step: "OPEN ACCESS",
    name: "Community",
    badge: "Free & Open Labs",
    summary: "Learn the first-principles math and test agent limits in your browser without a GPU or account.",
    points: [
      "Plain-language engineering guides built from real multi-step failures",
      "Interactive browser simulators and reproducible Python verification labs",
      "Offline investor, enterprise, and technical decks plus whitepapers",
    ],
    href: "/library?tab=playground",
    cta: "Explore open labs →",
  },
  {
    step: "TEAM WORKSPACE",
    name: "Team",
    badge: "Governed Workspace",
    summary: "Run bounded multi-step tasks with locked regression checks and human sign-off on risky writes.",
    points: [
      "ForgeProof, VaultOps, CiteDesk, and ScottyStudio in one workspace",
      "Isolated tool execution with locked test gates and source-linked dossiers",
      "Human approval checkpoints before any consequential external change",
    ],
    href: "/workspace",
    cta: "Open team workspace →",
  },
  {
    step: "ENTERPRISE",
    name: "Enterprise",
    badge: "Multi-Tenant & Audit-Ready",
    summary: "Operate agents under tenant policy caps, consent tracking, and full reviewable audit trails.",
    points: [
      "Tenant-isolated workspaces, policy caps, and approval routing",
      "Complete run traces, consent records, and verifiable proof bundles",
      "Live service-level readings, traffic limits, and hardware scale models",
    ],
    href: "/platform",
    cta: "Inspect platform blueprint →",
  },
];

type BackendCheckState = {
  status: "idle" | "checking" | "live" | "fallback";
  badge: string;
  detail: string;
};

function computeLocalRoi(monthlyTasks: number, avgTurns: number, stepReliabilityPct: number) {
  const p = stepReliabilityPct / 100;
  const repeatedMathSavedPct = Math.round(((avgTurns - 1) / avgTurns) * 100);
  const rawFiveStepPct = Math.pow(p, 5) * 100;
  const checkedStep = Math.min(0.998, 1 - Math.pow(1 - p, 2));
  const checkedFiveStepPct = Math.pow(checkedStep, 5) * 100;
  const reliabilityLiftPts = Math.max(0, checkedFiveStepPct - rawFiveStepPct);
  const avoidedFailures = Math.round(monthlyTasks * (reliabilityLiftPts / 100));
  const humanHoursSaved = Math.round(avoidedFailures * 0.1);
  return {
    repeatedMathSavedPct,
    rawFiveStepPct,
    checkedFiveStepPct,
    reliabilityLiftPts,
    avoidedFailures,
    humanHoursSaved,
  };
}

function RoiCalculatorSection() {
  const [monthlyTasks, setMonthlyTasks] = useState(10000);
  const [avgTurns, setAvgTurns] = useState(12);
  const [stepReliabilityPct, setStepReliabilityPct] = useState(90);
  const [serverOverride, setServerOverride] = useState<{
    repeatedMathSavedPct?: number;
    reliabilityLiftPts?: number;
    humanHoursSaved?: number;
  } | null>(null);
  const [checkState, setCheckState] = useState<BackendCheckState>({
    status: "idle",
    badge: "Ready to verify",
    detail: "Sliders update live in your browser. Click verify to test the running API.",
  });

  const localRoi = computeLocalRoi(monthlyTasks, avgTurns, stepReliabilityPct);
  const repeatedMathSavedPct = serverOverride?.repeatedMathSavedPct ?? localRoi.repeatedMathSavedPct;
  const reliabilityLiftPts = serverOverride?.reliabilityLiftPts ?? localRoi.reliabilityLiftPts;
  const humanHoursSaved = serverOverride?.humanHoursSaved ?? localRoi.humanHoursSaved;

  function handleSliderChange(setter: (value: number) => void, value: number) {
    setter(value);
    setServerOverride(null);
  }

  async function verifyLiveBackend() {
    setCheckState({
      status: "checking",
      badge: "Checking live API…",
      detail: "Calling /healthz and POST /api/v1/public/roi-estimate.",
    });

    let healthOk = false;
    let healthEnv = "";
    try {
      const healthRes = await fetch("/healthz", { headers: { Accept: "application/json" } });
      if (healthRes.ok) {
        const healthJson = (await healthRes.json()) as { status?: string; environment?: string };
        healthOk = healthJson.status === "ok" || healthRes.ok;
        healthEnv = healthJson.environment ? ` (${healthJson.environment})` : "";
      }
    } catch {
      healthOk = false;
    }

    try {
      const roiRes = await fetch("/api/v1/public/roi-estimate", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({
          monthly_tasks: monthlyTasks,
          avg_turns_per_task: avgTurns,
          single_step_reliability_pct: stepReliabilityPct,
          single_step_reliability: Number((stepReliabilityPct / 100).toFixed(4)),
        }),
      });
      if (roiRes.ok) {
        const roiJson = (await roiRes.json()) as Record<string, unknown>;
        const nextOverride: {
          repeatedMathSavedPct?: number;
          reliabilityLiftPts?: number;
          humanHoursSaved?: number;
        } = {};
        if (typeof roiJson.repeated_math_saved_pct === "number") {
          nextOverride.repeatedMathSavedPct = Math.round(roiJson.repeated_math_saved_pct);
        } else if (typeof roiJson.cached_prompt_savings_pct === "number") {
          nextOverride.repeatedMathSavedPct = Math.round(roiJson.cached_prompt_savings_pct);
        }
        if (typeof roiJson.five_step_reliability_lift_pts === "number") {
          nextOverride.reliabilityLiftPts = roiJson.five_step_reliability_lift_pts;
        } else if (typeof roiJson.reliability_lift_pct === "number") {
          nextOverride.reliabilityLiftPts = roiJson.reliability_lift_pct;
        }
        if (typeof roiJson.human_review_hours_saved_per_month === "number") {
          nextOverride.humanHoursSaved = Math.round(roiJson.human_review_hours_saved_per_month);
        } else if (typeof roiJson.human_hours_saved_monthly === "number") {
          nextOverride.humanHoursSaved = Math.round(roiJson.human_hours_saved_monthly);
        }
        setServerOverride(Object.keys(nextOverride).length > 0 ? nextOverride : null);
        setCheckState({
          status: "live",
          badge: "Live backend verified",
          detail: `GET /healthz ok${healthEnv} · POST /api/v1/public/roi-estimate returned 200.`,
        });
        return;
      }
    } catch {
      // Graceful fallback handled below
    }

    setServerOverride(null);
    if (healthOk) {
      setCheckState({
        status: "fallback",
        badge: "API online · Local ROI fallback",
        detail: `GET /healthz ok${healthEnv}. Server ROI route unavailable; showing verified local browser math.`,
      });
    } else {
      setCheckState({
        status: "fallback",
        badge: "Offline mode · Local math verified",
        detail: "Live API is unreachable right now. Showing deterministic local browser calculations.",
      });
    }
  }

  return (
    <section className="roi-section" id="roi-calculator" aria-labelledby="roi-title">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Live backend check &amp; enterprise ROI estimator</p>
          <h2 id="roi-title">Measure saved prompt work, reliability lift, and review hours.</h2>
        </div>
        <span>INTERACTIVE</span>
      </div>
      <div className="roi-layout">
        <div className="roi-controls">
          <div className="roi-slider-group">
            <div className="roi-slider-head">
              <label htmlFor="roi-monthly-tasks">Monthly Agent Tasks</label>
              <output htmlFor="roi-monthly-tasks">{monthlyTasks.toLocaleString()}</output>
            </div>
            <input
              id="roi-monthly-tasks"
              type="range"
              min={1000}
              max={100000}
              step={1000}
              value={monthlyTasks}
              onChange={(event) => handleSliderChange(setMonthlyTasks, Number(event.target.value))}
            />
            <span className="roi-range-scale"><span>1,000</span><span>100,000 tasks / mo</span></span>
          </div>

          <div className="roi-slider-group">
            <div className="roi-slider-head">
              <label htmlFor="roi-avg-turns">Average Turns per Task</label>
              <output htmlFor="roi-avg-turns">{avgTurns} turns</output>
            </div>
            <input
              id="roi-avg-turns"
              type="range"
              min={4}
              max={30}
              step={1}
              value={avgTurns}
              onChange={(event) => handleSliderChange(setAvgTurns, Number(event.target.value))}
            />
            <span className="roi-range-scale"><span>4 turns</span><span>30 turns</span></span>
          </div>

          <div className="roi-slider-group">
            <div className="roi-slider-head">
              <label htmlFor="roi-step-reliability">Single-Step Reliability %</label>
              <output htmlFor="roi-step-reliability">{stepReliabilityPct}%</output>
            </div>
            <input
              id="roi-step-reliability"
              type="range"
              min={75}
              max={98}
              step={1}
              value={stepReliabilityPct}
              onChange={(event) => handleSliderChange(setStepReliabilityPct, Number(event.target.value))}
            />
            <span className="roi-range-scale"><span>75%</span><span>98% per step</span></span>
          </div>

          <div className="roi-verify-row">
            <button
              type="button"
              className="button-link roi-verify-btn"
              onClick={verifyLiveBackend}
              disabled={checkState.status === "checking"}
            >
              {checkState.status === "checking"
                ? "Verifying Live Backend…"
                : "Verify Live Backend & Run Server ROI Check"}
            </button>
            <div className={`roi-status-badge roi-status-${checkState.status}`} role="status" aria-live="polite">
              <strong>{checkState.badge}</strong>
              <span>{checkState.detail}</span>
            </div>
          </div>
        </div>

        <div className="roi-outputs">
          <article className="roi-metric-card">
            <span className="roi-metric-label">Repeated Math Saved (Frozen Prompt Top)</span>
            <strong className="roi-metric-value">{repeatedMathSavedPct}%</strong>
            <p>
              Keeping the top instructions unchanged skips re-reading them on {avgTurns - 1} of {avgTurns} turns.
            </p>
          </article>
          <article className="roi-metric-card roi-metric-highlight">
            <span className="roi-metric-label">5-Step Reliability Lift (With Checkpoints)</span>
            <strong className="roi-metric-value">+{reliabilityLiftPts.toFixed(1)} pts</strong>
            <p>
              Five-step completion rises from {localRoi.rawFiveStepPct.toFixed(1)}% without checks to{" "}
              {localRoi.checkedFiveStepPct.toFixed(1)}% with locked checkpoints and one bounded retry.
            </p>
          </article>
          <article className="roi-metric-card">
            <span className="roi-metric-label">Human Review Hours Saved / Month</span>
            <strong className="roi-metric-value">{humanHoursSaved.toLocaleString()} hrs</strong>
            <p>
              Estimated at 6 minutes of manual triage saved across {localRoi.avoidedFailures.toLocaleString()} prevented
              multi-step failures each month.
            </p>
          </article>
        </div>
      </div>
    </section>
  );
}

function LandingFooter() {
  return (
    <footer className="landing-footer">
      <a href="/">Agent OS</a>
      <span>Evidence-first agent systems</span>
      <a href="/platform">Platform Blueprint</a>
      <a href="/library">Research Library</a>
      <a href="/guide">Drawing Set</a>
      <a href="/workspace">Open workspace →</a>
    </footer>
  );
}

export function LandingPage() {
  useEffect(() => {
    document.title = "Agent OS · Evidence-first agent systems";
  }, []);
  return (
    <>
      <header className="landing-header">
        <a className="landing-brand" href="/" aria-label="Agent OS home"><i>∷</i> Agent OS</a>
        <nav aria-label="Main navigation">
          <a href="#products">Products</a>
          <a href="/platform">Platform Blueprint</a>
          <a href="#research-library">Research Library</a>
          <a href="/guide">Drawing Set</a>
          <a href="#approach">Approach</a>
        </nav>
        <ThemeToggle />
      </header>
      <main>
        <section className="landing-hero">
          <div className="hero-copy">
            <p className="eyebrow">{landingSections.hero.meta.eyebrow}</p>
            <h1>{landingSections.hero.meta.headline}</h1>
            <p className="landing-lede">{landingSections.hero.meta.lede}</p>
            <div className="landing-actions">
              <a className="button-link" href="/workspace">Open the workspace</a>
              <a className="text-link" href="/library">Explore Research Library →</a>
              <a className="text-link" href="#press-kit">Read Whitepapers &amp; Decks ↓</a>
            </div>
            <p className="landing-note">{landingSections.hero.meta.note}</p>
          </div>
          <div className="hero-art" aria-label="A task moves through plan, review, and proof">
            {landingSections.hero.cards.map((step, idx) => (
              <div key={step.label}>
                <div className={`flow-card ${idx === 0 ? "flow-source" : idx === 1 ? "flow-review" : "flow-proof"}`}>
                  <small>{step.label.toUpperCase()}</small>
                  <strong>{step.title}</strong>
                  <span>{step.body}</span>
                </div>
                {idx < landingSections.hero.cards.length - 1 && (
                  <div className="flow-line" aria-hidden="true">↓</div>
                )}
              </div>
            ))}
          </div>
        </section>
        <section className="start-here-section" id="start-here" aria-labelledby="start-here-title">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{landingSections.first_principles.meta.eyebrow}</p>
              <h2 id="start-here-title">{landingSections.first_principles.meta.heading}</h2>
            </div>
            <span>{landingSections.first_principles.meta.tag}</span>
          </div>
          <div className="start-here-grid">
            {startHereCards.map((card) => (
              <article className="start-here-card" key={card.title}>
                <span className="start-here-step">{card.step}</span>
                <h3>{card.title}</h3>
                <p>{card.body}</p>
              </article>
            ))}
          </div>
          <div className="start-here-links">
            <a className="button-link" href="/exports/all-9-fields-whitepaper.html" target="_blank" rel="noopener noreferrer">Read the Plain-English Whitepaper →</a>
            <a className="text-link" href="/exports/agent-os-state-of-field-startups-patents-deck.html" target="_blank" rel="noopener noreferrer">Open the State of the Field Keynote →</a>
            <a className="text-link" href="/library?tab=landscape">Explore Startups, Patents &amp; Whitespace →</a>
          </div>
        </section>
        <LandingVisuals />
        <section className="product-section" id="products" aria-labelledby="products-title">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{landingSections.shared_safety_core.meta.eyebrow}</p>
              <h2 id="products-title">{landingSections.shared_safety_core.meta.heading}</h2>
            </div>
            <span>{landingSections.shared_safety_core.meta.tag}</span>
          </div>
          <div className="product-grid">
            {products.map((product) => (
              <article className="product-card" key={product.id}>
                <div className="product-card-top"><span className="product-mark" aria-hidden="true">{product.mark}</span><span className="product-category">{product.eyebrow}</span></div>
                <h3>{product.name}</h3>
                <p className="product-headline">{product.headline}</p>
                <p>{product.description}</p>
                <a href={`/products/${product.id}`} aria-label={`Explore ${product.name}`}>Explore product <span aria-hidden="true">↗</span></a>
              </article>
            ))}
          </div>
        </section>
        <section className="product-section" id="research-library" aria-labelledby="library-title">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{landingSections.research_and_course_studio.meta.eyebrow}</p>
              <h2 id="library-title">{landingSections.research_and_course_studio.meta.heading}</h2>
            </div>
            <span>{landingSections.research_and_course_studio.meta.tag}</span>
          </div>
          <div className="product-grid">
            {researchSurfaces.map((item) => (
              <article className="product-card" key={item.title}>
                <div className="product-card-top">
                  <span className="product-mark" aria-hidden="true">{item.mark}</span>
                  <span className="product-category">{item.category}</span>
                </div>
                <h3>{item.title}</h3>
                <p className="product-headline">{item.headline}</p>
                <p>{item.description}</p>
                <a href={item.href} aria-label={item.ariaLabel ?? item.cta}>{item.cta} <span aria-hidden="true">↗</span></a>
              </article>
            ))}
          </div>
        </section>
        <RoiCalculatorSection />
        <section className="press-kit-section" id="press-kit" aria-labelledby="press-kit-title">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{landingSections.whitepapers_and_slide_decks.meta.eyebrow}</p>
              <h2 id="press-kit-title">{landingSections.whitepapers_and_slide_decks.meta.heading}</h2>
            </div>
            <span>{landingSections.whitepapers_and_slide_decks.meta.tag}</span>
          </div>
          <div className="product-grid">
            {pressKitItems.map((item) => (
              <article className="product-card" key={item.href}>
                <div className="product-card-top">
                  <span className="product-mark" aria-hidden="true">{item.mark}</span>
                  <span className="product-category">{item.category}</span>
                </div>
                <h3>{item.title}</h3>
                <p className="product-headline">{item.headline}</p>
                <p>{item.description}</p>
                <a href={item.href} target="_blank" rel="noopener noreferrer">
                  {item.cta} <span aria-hidden="true">↗</span>
                </a>
              </article>
            ))}
          </div>
        </section>
        <section className="tiers-section" id="tiers" aria-labelledby="tiers-title">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{landingSections.deployment_scope.meta.eyebrow}</p>
              <h2 id="tiers-title">{landingSections.deployment_scope.meta.heading}</h2>
            </div>
            <span>{landingSections.deployment_scope.meta.tag}</span>
          </div>
          <div className="tiers-grid">
            {deploymentTiers.map((tier) => (
              <article className="tier-card" key={tier.name}>
                <div className="tier-card-head">
                  <span className="start-here-step">{tier.step}</span>
                  <span className="tier-badge">{tier.badge}</span>
                </div>
                <h3>{tier.name}</h3>
                <p className="tier-summary">{tier.summary}</p>
                <ul className="tier-list">
                  {tier.points.map((point) => (
                    <li key={point}>{point}</li>
                  ))}
                </ul>
                <a className="text-link tier-link" href={tier.href}>{tier.cta}</a>
              </article>
            ))}
          </div>
        </section>
        <section className="approach-section" id="approach">
          <div><p className="eyebrow">Built-in boundaries</p><h2>Every step keeps its limits, tests, and proof intact.</h2></div>
          <div className="approach-copy"><p>Tasks start with a defined scope. The platform pauses for clarification or approval, then attaches verification and source evidence to the final result.</p><a className="text-link" href="/workspace">Continue to the workspace →</a></div>
        </section>
      </main>
      <LandingFooter />
    </>
  );
}

export function PublicLanding() {
  const path = window.location.pathname;
  const productId = path.startsWith("/products/") ? path.slice("/products/".length).replace(/\/$/, "") : "";
  return productId ? <ProductPage id={productId} /> : <LandingPage />;
}
