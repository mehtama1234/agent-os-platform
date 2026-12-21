import { useEffect, useState } from "react";
import { Button } from "./signal-desk-ui/src/components/Button";
import "./landing.css";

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
          <a href="/s2s">Sense-to-Silicon</a>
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
            {product.capabilities.map((capability, index) => (
              <article className="capability-card" key={capability}>
                <span>0{index + 1}</span>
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
    category: "5 Courses · 47 Briefs",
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
    category: "95 Trends · 28 Courses",
    title: "3-Lens Frontier Atlas",
    headline: "Triangulate academia, frontier labs, and industry.",
    description:
      "Inspect 95 source-verified trends and 461 cross-course briefs mapped across the 6 Fundamental Limits with interactive topic filtering.",
    href: "/library?tab=atlas",
    cta: "Open 3-Lens Frontier Atlas",
    ariaLabel: "Open 3-Lens Frontier Atlas",
  },
  {
    mark: "L",
    category: "10 Simulators · 36 Verified Labs",
    title: "Zero-GPU Lab Playground",
    headline: "Test the math before burning GPU hours.",
    description:
      "Run interactive browser simulators for saved prompt math, 5-in-a-row reliability, false-pass ceilings, parallel training queues, and stuck-retry loops.",
    href: "/library?tab=playground",
    cta: "Launch Lab Playground",
    ariaLabel: "Launch Lab Playground",
  },
  {
    mark: "S",
    category: "Live Scale Evidence",
    title: "Sense-to-Silicon (/s2s)",
    headline: "Trace workload economics down to the hardware.",
    description:
      "Inspect live scale models, speed and capacity limits, and verified runtime evidence directly from the live platform.",
    href: "/s2s",
    cta: "Open Sense-to-Silicon",
    ariaLabel: "Open Sense-to-Silicon",
  },
];

const startHereCards = [
  {
    step: "01 / THE BASICS",
    title: "What an AI Agent is",
    body: "An AI agent is software that reads a goal, uses real tools like code editors or databases, and completes multi-step work on its own—like a junior coworker who can actually click buttons, not just chat.",
  },
  {
    step: "02 / THE PROBLEM",
    title: "Why simple demos break on real work",
    body: "An assistant that gets 90% of single steps right still fails more than half the time on a 10-step job. Without locked checks, it can guess, get stuck in retry loops, or change the wrong record silently.",
  },
  {
    step: "03 / THE SOLUTION",
    title: "How this platform solves it",
    body: "Agent OS runs every tool call inside a locked box, pauses for human approval on risky actions, checks work against locked tests, and turns real outcomes into safer updates.",
  },
];

function LandingFooter() {
  return (
    <footer className="landing-footer">
      <a href="/">Agent OS</a>
      <span>Evidence-first agent systems</span>
      <a href="/platform">Platform Blueprint</a>
      <a href="/library">Research Library</a>
      <a href="/s2s">Sense-to-Silicon</a>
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
          <a href="/s2s">Sense-to-Silicon</a>
          <a href="#approach">Approach</a>
        </nav>
        <ThemeToggle />
      </header>
      <main>
        <section className="landing-hero">
          <div className="hero-copy">
            <p className="eyebrow">A platform for governed agent work</p>
            <h1>Move from agent action to evidence you can review.</h1>
            <p className="landing-lede">Agent OS connects supervised execution, verification, and source-bound learning in one workspace.</p>
            <div className="landing-actions">
              <a className="button-link" href="/workspace">Open the workspace</a>
              <a className="text-link" href="/library">Explore Research Library →</a>
              <a className="text-link" href="#products">Explore the products ↓</a>
            </div>
            <p className="landing-note">Hosted capabilities remain gated by tenant policy, authorization, and field evidence.</p>
          </div>
          <div className="hero-art" aria-label="A task moves through plan, review, and proof">
            <div className="flow-card flow-source"><small>01 / REQUEST</small><strong>Bounded task</strong><span>Intent and scope</span></div>
            <div className="flow-line" aria-hidden="true">↓</div>
            <div className="flow-card flow-review"><small>02 / SUPERVISE</small><strong>Human checkpoints</strong><span>Clarify · approve · inspect</span></div>
            <div className="flow-line" aria-hidden="true">↓</div>
            <div className="flow-card flow-proof"><small>03 / VERIFY</small><strong>Reviewable evidence</strong><span>Trace · tests · history</span></div>
          </div>
        </section>
        <section className="start-here-section" id="start-here" aria-labelledby="start-here-title">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Start here · Zero AI background needed</p>
              <h2 id="start-here-title">New to AI Agents? Start Here (No AI Background Needed)</h2>
            </div>
            <span>01 — 03</span>
          </div>
          <div className="start-here-grid">
            {startHereCards.map((card) => (
              <article className="start-here-card" key={card.step}>
                <span className="start-here-step">{card.step}</span>
                <h3>{card.title}</h3>
                <p>{card.body}</p>
              </article>
            ))}
          </div>
          <div className="start-here-links">
            <a className="button-link" href="/library?tab=whitepaper">Read the Plain-English Whitepaper →</a>
            <a className="text-link" href="/library?tab=deck">View the 16-Slide Conference Deck →</a>
          </div>
        </section>
        <section className="product-section" id="products" aria-labelledby="products-title">
          <div className="section-heading"><div><p className="eyebrow">Four connected products</p><h2 id="products-title">One platform, focused workspaces.</h2></div><span>01 — 04</span></div>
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
              <p className="eyebrow">First-principles research &amp; course studio</p>
              <h2 id="library-title">Courses, 95 frontier trends, and live Zero-GPU labs.</h2>
            </div>
            <span>01 — 04</span>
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
        <section className="approach-section" id="approach">
          <div><p className="eyebrow">How it works</p><h2>Every step keeps its boundaries.</h2></div>
          <div className="approach-copy"><p>Tasks start with a defined scope. The platform can pause for clarification or approval, then attach verification and lineage evidence to the result.</p><a className="text-link" href="/workspace">Continue to the workspace →</a></div>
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
