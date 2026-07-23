import os

file_path = 'c:/Users/jalle/VSC/tv_merge/ui/workflow.html'
with open(file_path, 'r', encoding='utf-8') as f:
    html = f.read()

# Replace inline CSS tokens
html = html.replace('var(--bg-subtle)', 'var(--surface-sunk)')
html = html.replace('var(--bg-surface)', 'var(--surface)')
html = html.replace('var(--bg-main)', 'var(--paper)')
html = html.replace('var(--text-main)', 'var(--ink)')
html = html.replace('var(--text-dim)', 'var(--ink-secondary)')
html = html.replace('var(--text-inverted)', 'var(--surface)')
html = html.replace('var(--bg-inverted)', 'var(--ink)')
html = html.replace('var(--border-dim)', 'var(--line)')
html = html.replace('var(--border-accent)', 'var(--accent)')
html = html.replace('var(--font-sans)', 'var(--font-body)')
html = html.replace('var(--text-sm)', '13px')
html = html.replace('var(--text-xs)', '12px')
html = html.replace('#6a84a6', 'var(--line-strong)')
html = html.replace('#2f4f77', 'var(--ink)')
html = html.replace('#f3f8ff', 'var(--accent-weak)')
html = html.replace('#7393b6', 'var(--line-strong)')
html = html.replace('#e8f2ff', 'var(--accent-weak)')
html = html.replace('#1d436d', 'var(--ink)')
html = html.replace('#466285', 'var(--ink-secondary)')
html = html.replace('#f2f8ff', 'var(--accent-weak)')
html = html.replace('#48678a', 'var(--line-strong)')
html = html.replace('#4a6280', 'var(--ink-secondary)')
html = html.replace('#9bb0c8', 'var(--line-strong)')
html = html.replace('#335572', 'var(--ink)')

new_html_start = '''<body class="bg-subtle">
<!-- Global Nav -->
<nav class="global-nav">
    <a href="/" class="global-nav-brand">
        <div class="global-nav-brand-icon">T</div>
        Touchless Valuation Engine
    </a>
    <div class="global-nav-links">
        <a href="workflow.html" class="global-nav-link">Workflow & Vision</a>
        <button class="btn btn-ghost btn-sm" onclick="alert('Login coming soon!')">Login</button>
    </div>
</nav>

<div class="page-container">
    <!-- Breadcrumb / context line -->
    <div class="breadcrumb mb-5">
        <a href="/">Home</a>
        <span class="breadcrumb-separator">/</span>
        <span class="text-small" style="color:var(--ink)">Interactive Agentic Flow</span>
    </div>

    <!-- Page Header (Universal Template) -->
    <div class="page-header">
        <div class="page-title-area">
            <h1 class="text-display">Touchless Valuation Flow</h1>
            <p class="text-body color-ink-secondary" style="max-width: 800px;">
                A step-by-step simulation demonstrating agent orchestration, extraction routing, and deterministic output.
            </p>
        </div>
        <div>
            <button class="btn btn-primary btn-lg" id="playBtnHeader">Play Simulation</button>
        </div>
    </div>
    
    <div class="page-section">
        <div class="flex gap-2 mb-5" style="flex-wrap: wrap;">
            <span class="badge badge-neutral">Source: TV_New version.xlsx</span>
            <span class="badge badge-accent">Peer Priority: Industry -&gt; Sector -&gt; Size/Scale -&gt; Geography</span>
            <span class="badge badge-positive">Valuation: EV/EBITDA Primary | EV/Revenue Fallback</span>
        </div>

        <section class="flow-layout">
          <section class="left-pane">
            <div class="tabs-nav view-tabs" style="margin-bottom: var(--space-4);">
              <button id="tabTimeline" class="tab-btn active" type="button">Vertical Timeline</button>
              <button id="tabFlowchart" class="tab-btn" type="button">Flowchart View</button>
            </div>

            <section id="timelinePanel" class="view-panel">
              <div><div class="timeline-head mb-3">
                <h2 class="text-h3 mb-2">End-to-End Agentic Timeline</h2>
                <div class="legend flex gap-3 text-small color-ink-secondary">
                  <span><span style="color:var(--positive)">●</span> Agent</span>
                  <span><span style="color:var(--warning)">●</span> API</span>
                  <span><span style="color:var(--accent)">●</span> Decision</span>
                  <span><span style="color:var(--negative)">●</span> Fallback</span>
                  <span><span style="color:var(--line)">●</span> Engine</span>
                </div>
              </div>
              <ol class="timeline" id="timeline"></ol></div>
            </section>

            <section id="flowchartPanel" class="view-panel hidden">
              <div><h2 class="text-h3 mb-2">Agentic Flowchart</h2>
              <p class="text-small color-ink-secondary mb-3">Flowchart notation: rounded process blocks, diamond decisions, I/O slanted blocks, fallback hexagons, and explicit PDF input/output documents.</p>
              <div class="flowchart-canvas">
                <svg id="flowchartSvg" viewBox="0 0 820 560" aria-label="Agentic flowchart"></svg>
              </div></div>
            </section>
          </section>

          <aside class="side">
            <h3 class="text-h3">Simulation Controls</h3>
            <p class="text-small color-ink-secondary mb-2">Play through the adaptive flow. If listed API does not return peers, fallback derives nearest listed peer from report context and continues.</p>

            <div class="flex gap-2 mb-4">
              <button id="prevBtn" class="btn btn-secondary btn-md" style="flex: 1">Previous</button>
              <button id="nextBtn" class="btn btn-secondary btn-md" style="flex: 1">Next</button>
              <button id="playBtn" class="btn btn-primary btn-md" style="flex: 1">Play</button>
            </div>

            <div class="ds-grid" style="gap: var(--space-2); grid-template-columns: 1fr 1fr; margin-bottom: var(--space-4);">
              <div class="card" style="padding: var(--space-3); text-align: center;">
                <strong id="kStep" class="text-h3">1/14</strong>
                <div class="text-caption color-ink-secondary">Current Step</div>
              </div>
              <div class="card" style="padding: var(--space-3); text-align: center;">
                <strong id="kProgress" class="text-h3">7%</strong>
                <div class="text-caption color-ink-secondary">Progress</div>
              </div>
              <div class="card" style="padding: var(--space-3); text-align: center;">
                <strong id="kMode" class="text-h3">Adaptive</strong>
                <div class="text-caption color-ink-secondary">Route</div>
              </div>
              <div class="card" style="padding: var(--space-3); text-align: center;">
                <strong id="kHuman" class="text-h3">Yes</strong>
                <div class="text-caption color-ink-secondary">HITL Required</div>
              </div>
            </div>

            <div id="detailBox" class="panel"></div>
          </aside>
        </section>
    </div>
</div>

<!-- Global Footer -->
<footer class="global-footer">
    <div class="text-small">© 2026 Touchless Valuation Engine. All rights reserved.</div>
    <div class="text-small">Confidential & Proprietary</div>
</footer>
'''

html_parts = html.split('<script>')
body_start_index = html_parts[0].find('<body class="bg-subtle">')
new_first_part = html_parts[0][:body_start_index] + new_html_start

html = new_first_part + '\n  <script>' + html_parts[1]

html = html.replace('badge border-default text-mono', 'badge badge-neutral')
html = html.replace('text-h4', 'text-h3')
html = html.replace('text-accent', '')
html = html.replace('border-accent', '')
html = html.replace('text-positive', '')
html = html.replace('border-positive', '')

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(html)
