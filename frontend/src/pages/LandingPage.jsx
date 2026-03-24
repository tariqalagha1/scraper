import React, { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import JsonPreview from '../components/JsonPreview';
import MetricChip from '../components/MetricChip';
import PipelineStepCard from '../components/PipelineStepCard';
import SectionHeader from '../components/SectionHeader';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';

const previewJson = [
  {
    title: "It's Only the Himalayas",
    price: 'GBP45.17',
    link: '/catalogue/its-only-the-himalayas_981/index.html',
  },
  {
    title: "Full Moon over Noah's Ark",
    price: 'GBP49.43',
    link: '/catalogue/full-moon-over-noahs-ark_811/index.html',
  },
];

const pipelineSteps = [
  { title: 'URL', status: 'success', description: 'A single URL enters the pipeline as the execution target.' },
  { title: 'Decision', status: 'success', description: 'The decision layer classifies the page and plans the selector strategy.' },
  { title: 'Extraction', status: 'success', description: 'The extraction engine reads the live DOM and collects records.' },
  { title: 'Validation', status: 'success', description: 'Quality scoring checks whether the output is safe to return.' },
  { title: 'Retry', status: 'skipped', description: 'The retry path only runs when validation detects weak output.' },
  { title: 'JSON', status: 'success', description: 'Structured output is returned in a clean machine-readable shape.' },
];

const features = [
  {
    title: 'Page Understanding',
    body: 'Classifies list, detail, article, and table pages before extraction begins.',
  },
  {
    title: 'Selector Generation',
    body: 'Builds and applies selector strategy based on detected page structure.',
  },
  {
    title: 'Self-Healing Retry',
    body: 'Retries once with repair logic when validation fails.',
  },
  {
    title: 'Domain Memory',
    body: 'Reuses successful domain strategies to improve later runs.',
  },
  {
    title: 'API Integration',
    body: 'Connects provider keys securely in the backend for AI-enhanced workflows.',
  },
];

const LandingPage = () => {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();
  const [url, setUrl] = useState('https://books.toscrape.com/catalogue/category/books/travel_2/index.html');
  const [requiresLogin, setRequiresLogin] = useState(false);
  const [loginUrl, setLoginUrl] = useState('');
  const [loginUsername, setLoginUsername] = useState('');
  const [loginPassword, setLoginPassword] = useState('');

  const liveMetrics = useMemo(
    () => [
      { label: 'Page Type', value: 'list' },
      { label: 'Decision', value: '0.82 confidence' },
      { label: 'Validation', value: 'pass' },
      { label: 'Retry', value: 'false' },
    ],
    []
  );

  const handleRun = () => {
    sessionStorage.setItem(
      'landing_extraction_intent',
      JSON.stringify({
        url,
        prompt: 'Extract structured product data',
        requiresLogin,
        login_url: requiresLogin ? loginUrl.trim() || null : null,
        login_username: requiresLogin ? loginUsername.trim() || null : null,
        // Avoid carrying raw target-site passwords through the login redirect path.
        login_password: isAuthenticated && requiresLogin ? loginPassword || null : null,
      })
    );
    navigate(isAuthenticated ? '/dashboard' : '/login');
  };

  return (
    <div className="mx-auto max-w-7xl px-6 py-12 lg:px-8 lg:py-20">
      <section className="relative overflow-hidden rounded-[40px] border border-white/10 bg-surface px-6 py-10 shadow-sm sm:px-8 lg:px-12 lg:py-14">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_left,rgba(0,200,255,0.14),transparent_28%),radial-gradient(circle_at_bottom_right,rgba(37,214,149,0.08),transparent_22%)]" />
        <div className="relative grid gap-12 xl:grid-cols-[1.08fr_0.92fr] xl:items-center">
          <div>
            <div className="inline-flex items-center gap-3 rounded-full border border-accent/20 bg-accentSoft px-4 py-2 text-sm text-accent">
              <span className="h-2.5 w-2.5 rounded-full bg-accent" />
              SmartOrchestrator Pipeline
            </div>
            <h1 className="mt-6 max-w-4xl text-5xl font-semibold tracking-[-0.04em] text-textMain sm:text-6xl lg:text-7xl">
              AI Extraction Engine, Not Just Scraping
            </h1>
            <p className="mt-7 max-w-3xl text-lg leading-8 text-textMuted sm:text-xl">
              Submit a URL and the system classifies the page, chooses extraction strategy, validates the result, retries only when needed, and returns structured output.
            </p>

            <div className="mt-10 rounded-[28px] border border-white/10 bg-surfaceAlt/70 p-5 shadow-sm">
              <div className="flex flex-col gap-4">
                <input
                  value={url}
                  onChange={(event) => setUrl(event.target.value)}
                  className="min-w-0 flex-1 rounded-2xl border border-white/10 bg-bg px-5 py-4 text-sm text-textMain outline-none ring-0 placeholder:text-textMuted/60 focus:border-accent/40"
                  placeholder="https://example.com/catalog"
                />
                <div className="flex flex-wrap items-center gap-3">
                  <button
                    type="button"
                    onClick={handleRun}
                    className="rounded-2xl bg-accent px-6 py-4 text-sm font-semibold text-bg transition hover:brightness-110"
                  >
                    Run Extraction
                  </button>
                  <StatusBadge status="success">Pipeline Ready</StatusBadge>
                </div>

                <div className="rounded-2xl border border-white/10 bg-bg/70 p-4">
                  <label className="flex cursor-pointer items-center gap-3 text-sm text-textMain">
                    <input
                      type="checkbox"
                      checked={requiresLogin}
                      onChange={(event) => setRequiresLogin(event.target.checked)}
                      className="h-4 w-4 rounded border border-white/20 bg-bg accent-accent"
                    />
                    Protected page access (optional)
                  </label>
                  <p className="mt-2 text-xs text-textMuted">
                    Use this when the target website requires login before scraping.
                  </p>

                  {requiresLogin && (
                    <div className="mt-3 grid gap-3 sm:grid-cols-2">
                      <input
                        value={loginUrl}
                        onChange={(event) => setLoginUrl(event.target.value)}
                        className="rounded-xl border border-white/10 bg-bg px-4 py-3 text-sm text-textMain outline-none placeholder:text-textMuted/60 focus:border-accent/40 sm:col-span-2"
                        placeholder="Login URL (optional)"
                      />
                      <input
                        value={loginUsername}
                        onChange={(event) => setLoginUsername(event.target.value)}
                        className="rounded-xl border border-white/10 bg-bg px-4 py-3 text-sm text-textMain outline-none placeholder:text-textMuted/60 focus:border-accent/40"
                        placeholder="Username or email"
                      />
                      <input
                        type="password"
                        value={loginPassword}
                        onChange={(event) => setLoginPassword(event.target.value)}
                        className="rounded-xl border border-white/10 bg-bg px-4 py-3 text-sm text-textMain outline-none placeholder:text-textMuted/60 focus:border-accent/40"
                        placeholder="Password"
                      />
                    </div>
                  )}
                </div>
              </div>
            </div>

            <div className="mt-10 grid gap-4 sm:grid-cols-2">
              <div className="rounded-[24px] border border-white/10 bg-surfaceAlt/80 p-6 shadow-sm">
                <p className="text-xs uppercase tracking-[0.18em] text-textMuted">What it does</p>
                <p className="mt-3 text-base font-semibold leading-7 text-textMain">Understands pages, extracts data, validates output, and learns by domain.</p>
              </div>
              <div className="rounded-[24px] border border-white/10 bg-surfaceAlt/80 p-6 shadow-sm">
                <p className="text-xs uppercase tracking-[0.18em] text-textMuted">Built for</p>
                <p className="mt-3 text-base font-semibold leading-7 text-textMain">Developers, operators, and AI workflows that need reliable structured extraction.</p>
              </div>
            </div>
          </div>

          <div className="rounded-[32px] border border-white/10 bg-surfaceAlt/85 p-6 shadow-sm">
            <div className="flex items-center justify-between gap-4">
              <div>
                <p className="text-xs uppercase tracking-[0.22em] text-textMuted">Live Execution Preview</p>
                <h2 className="mt-2 text-2xl font-semibold text-textMain">A real pipeline snapshot</h2>
              </div>
              <StatusBadge status="success">Completed</StatusBadge>
            </div>
            <div className="mt-6 grid gap-3 sm:grid-cols-2">
              {liveMetrics.map((metric) => (
                <MetricChip key={metric.label} label={metric.label} value={metric.value} />
              ))}
            </div>
            <div className="mt-6 rounded-[24px] border border-white/10 bg-bg/90 p-4">
              <JsonPreview data={previewJson} />
            </div>
          </div>
        </div>
      </section>

      <section className="mt-28">
        <SectionHeader
          eyebrow="System Flow"
          title="URL to structured data through a visible AI pipeline"
          description="The UI mirrors the real execution path: input, decision, extraction, validation, retry, and output."
        />
        <div className="mt-14 grid gap-5 xl:grid-cols-6">
          {pipelineSteps.map((step, index) => (
            <div key={step.title} className="relative">
              <PipelineStepCard
                title={step.title}
                status={step.status}
                description={step.description}
              />
              {index < pipelineSteps.length - 1 && (
                <div className="absolute right-[-12px] top-1/2 hidden h-px w-6 bg-accent/40 xl:block" />
              )}
            </div>
          ))}
        </div>
      </section>

      <section className="mt-28">
        <SectionHeader
          eyebrow="Core Features"
          title="Only the system capabilities that actually exist"
          description="Every feature shown here maps directly to the current backend execution architecture."
        />
        <div className="mt-14 grid gap-6 md:grid-cols-2 xl:grid-cols-5">
          {features.map((feature) => (
            <div key={feature.title} className="rounded-[28px] border border-white/10 bg-surfaceAlt p-7 shadow-sm">
              <div className="inline-flex rounded-full border border-white/10 bg-bg/70 px-3 py-1">
                <span className="text-[11px] uppercase tracking-[0.18em] text-accent">Real capability</span>
              </div>
              <h3 className="mt-4 text-xl font-semibold text-textMain">{feature.title}</h3>
              <p className="mt-3 text-sm leading-7 text-textMuted">{feature.body}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};

export default LandingPage;
