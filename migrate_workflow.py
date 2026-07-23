import re
import sys

def migrate_workflow():
    with open("ui/workflow.html", "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Replace the entire <head> section up to </style>
    head_start = content.find("<head>")
    style_end = content.find("</style>") + len("</style>")
    
    new_head = """<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Touchless Valuation - Agentic Flow</title>
  <link rel="stylesheet" href="design-system.css" />
  <style>
    /* Specific interactive flow styles layered on design system */
    .flow-layout {
      display: grid;
      grid-template-columns: 1fr 340px;
      gap: var(--space-6);
      align-items: start;
    }
    
    @media (max-width: 1080px) {
      .flow-layout { grid-template-columns: 1fr; }
    }

    .view-tabs {
      display: inline-flex;
      gap: var(--space-2);
      margin-bottom: var(--space-4);
    }
    
    .view-tabs button {
      padding: var(--space-2) var(--space-4);
      background: var(--bg-surface);
      border: 1px solid var(--border-dim);
      border-radius: var(--radius-sm);
      color: var(--text-dim);
      font-family: var(--font-sans);
      font-weight: 500;
      font-size: var(--text-sm);
      cursor: pointer;
    }
    
    .view-tabs button.active {
      background: var(--bg-inverted);
      color: var(--text-inverted);
      border-color: var(--bg-inverted);
    }
    
    .timeline {
      list-style: none;
      margin: 0;
      padding: 0;
      max-height: 72vh;
      overflow-y: auto;
      padding-right: var(--space-2);
      display: grid;
      gap: var(--space-3);
    }

    .stage-group {
      border: 1px solid var(--border-dim);
      border-radius: var(--radius-md);
      background: var(--bg-surface);
      overflow: hidden;
    }
    
    .stage-group.active {
      border-color: var(--border-accent);
      box-shadow: var(--shadow-sm);
    }
    
    .stage-toggle {
      width: 100%;
      border: 0;
      border-bottom: 1px solid var(--border-dim);
      background: var(--bg-subtle);
      color: var(--text-main);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--space-3);
      padding: var(--space-3);
      font-family: var(--font-sans);
      font-size: var(--text-sm);
      font-weight: 600;
      cursor: pointer;
    }
    
    .stage-toggle .left {
      display: grid;
      gap: 2px;
      text-align: left;
    }
    
    .stage-toggle .left small {
      font-size: var(--text-xs);
      color: var(--text-dim);
      font-weight: 400;
    }

    .stage-steps {
      list-style: none;
      margin: 0;
      padding: var(--space-3) var(--space-3) var(--space-3) var(--space-6);
      position: relative;
      display: grid;
      gap: var(--space-3);
    }
    
    .stage-steps.collapsed { display: none; }
    
    .stage-steps::before {
      content: "";
      position: absolute;
      left: 15px;
      top: 8px;
      bottom: 8px;
      width: 2px;
      background: var(--border-dim);
    }
    
    .step {
      position: relative;
      padding: 0 0 var(--space-3) var(--space-4);
      opacity: 0.6;
      transition: opacity 0.2s;
    }
    
    .step::before {
      content: "";
      position: absolute;
      left: -13px;
      top: 14px;
      width: 12px;
      height: 12px;
      border-radius: 50%;
      border: 2px solid var(--border-dim);
      background: var(--bg-main);
      z-index: 1;
    }
    
    .step.active {
      opacity: 1;
    }
    
    .step.active::before {
      border-color: var(--accent);
      background: var(--accent);
      box-shadow: 0 0 0 4px rgba(28, 92, 171, 0.15);
    }
    
    .step.past { opacity: 0.85; }
    
    .step-card {
      border: 1px solid var(--border-dim);
      background: var(--bg-main);
      border-radius: var(--radius-sm);
      padding: var(--space-3);
      cursor: pointer;
    }
    
    .step.active .step-card {
      border-color: var(--border-accent);
      box-shadow: var(--shadow-sm);
    }
    
    /* Flowchart */
    .flowchart-canvas {
      min-height: 520px;
      border: 1px solid var(--border-dim);
      border-radius: var(--radius-sm);
      background: var(--bg-subtle);
      padding: var(--space-3);
      overflow: auto;
    }
    
    /* Type colors (mapped to DS variables) */
    .step.type-agent .step-card { border-left: 4px solid var(--positive); }
    .step.type-api .step-card { border-left: 4px solid var(--warning); }
    .step.type-decision .step-card { border-left: 4px solid var(--accent); }
    .step.type-fallback .step-card { border-left: 4px solid var(--negative); }
    .step.type-engine .step-card { border-left: 4px solid var(--border-dim); }

    .side {
      position: sticky;
      top: var(--space-4);
      display: grid;
      gap: var(--space-4);
      align-content: start;
    }
    
    .btns {
      display: grid;
      grid-template-columns: 1fr 1fr 1fr;
      gap: var(--space-2);
    }
    
    .kpis {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: var(--space-2);
    }
    
    .kpi {
      border: 1px solid var(--border-dim);
      border-radius: var(--radius-sm);
      text-align: center;
      padding: var(--space-3);
      background: var(--bg-surface);
    }
    
    .hidden { display: none !important; }
  </style>
</head>"""

    content = content[:head_start] + new_head + content[style_end:]

    # 2. Replace the HTML shell to use page-container and global-nav
    body_pattern = r'<main class="page">\s*<header class="hero">.*?</header>\s*<section class="layout">'
    
    new_body_start = """<div class="page-container">
    <nav class="global-nav">
      <div class="nav-brand">Touchless Valuation Engine</div>
      <div class="nav-meta">Deterministic Equity Research · Full Data Provenance · Non-AI Vibe</div>
    </nav>
    <nav class="breadcrumb">
      <a href="index.html">Home</a> /
      <span>Interactive Agentic Flow</span>
    </nav>
    <div class="page-content">
      <header class="page-header" style="margin-bottom: var(--space-6);">
        <h1 class="text-h2">Touchless Valuation Flow</h1>
        <p class="text-body text-dim" style="max-width: 800px; margin-top: var(--space-2);">A step-by-step simulation demonstrating agent orchestration, extraction routing, and deterministic output.</p>
        <div style="display: flex; gap: var(--space-2); margin-top: var(--space-4); flex-wrap: wrap;">
          <span class="badge border-default text-mono">Source: TV_New version.xlsx</span>
          <span class="badge border-accent text-accent">Peer Priority: Industry -> Sector -> Size/Scale -> Geography</span>
          <span class="badge border-positive text-positive">Valuation: EV/EBITDA Primary | EV/Revenue Fallback</span>
        </div>
      </header>

      <section class="flow-layout">"""

    content = re.sub(r'<body.*?>', '<body class="bg-subtle">', content)
    content = re.sub(body_pattern, new_body_start, content, flags=re.DOTALL)
    
    # Also adjust the closing tags
    content = content.replace("</main>", "</div>\n</div>")
    
    # 3. Adjust the timeline and flowchart containers
    content = content.replace('<section id="timelinePanel" class="timeline-shell view-panel">', '<section id="timelinePanel" class="view-panel">')
    content = content.replace('<section id="flowchartPanel" class="flowchart-shell view-panel hidden">', '<section id="flowchartPanel" class="view-panel hidden">')
    
    # Ensure badges get the right class
    content = content.replace('<span class="badge">', '<span class="badge border-default text-mono">')
    
    # Panel wrapper for left panes
    content = content.replace('<div class="timeline-head">', '<div><div class="timeline-head">')
    content = content.replace('</ol>\n        </section>', '</ol></div>\n        </section>')
    content = content.replace('<h2>Agentic Flowchart</h2>', '<div><h2>Agentic Flowchart</h2>')
    content = content.replace('</svg>\n          </div>\n        </section>', '</svg>\n          </div></div>\n        </section>')

    # 4. Javascript updates for class injections
    # 5. Fix Javascript SVG colors to use CSS variables
    js_replacements = {
        "'#edf4ff'": "getComputedStyle(document.body).getPropertyValue('--bg-subtle')",
        "'#eefaf2'": "getComputedStyle(document.body).getPropertyValue('--bg-surface')",
        "'#fff7ec'": "getComputedStyle(document.body).getPropertyValue('--bg-subtle')",
        "'#ecf9fc'": "getComputedStyle(document.body).getPropertyValue('--bg-main')",
        "'#ffffff'": "getComputedStyle(document.body).getPropertyValue('--bg-surface')",
        "'#163f6b'": "getComputedStyle(document.body).getPropertyValue('--text-main')",
        "'#446084'": "getComputedStyle(document.body).getPropertyValue('--text-dim')",
        "'#315270'": "getComputedStyle(document.body).getPropertyValue('--text-main')",
        "'#89a1be'": "getComputedStyle(document.body).getPropertyValue('--border-dim')",
        "'#87a1bf'": "getComputedStyle(document.body).getPropertyValue('--border-dim')",
        "'#6e8fb3'": "getComputedStyle(document.body).getPropertyValue('--border-accent')",
        "'#2a68cc'": "getComputedStyle(document.body).getPropertyValue('--accent')",
        "'#d6e2f0'": "getComputedStyle(document.body).getPropertyValue('--border-dim')",
        "'#2e7d4f'": "getComputedStyle(document.body).getPropertyValue('--positive')",
        "'#b16e2d'": "getComputedStyle(document.body).getPropertyValue('--warning')",
        "'#8f5d1e'": "getComputedStyle(document.body).getPropertyValue('--accent')",
        "'#b6523f'": "getComputedStyle(document.body).getPropertyValue('--negative')",
        "'#1f7082'": "getComputedStyle(document.body).getPropertyValue('--text-dim')",
        "'#dff3e7'": "getComputedStyle(document.body).getPropertyValue('--bg-surface')",
        "'#feece8'": "getComputedStyle(document.body).getPropertyValue('--bg-surface')",
        
        # UI controls replacements
        '<article class="step-card">': '<article class="panel">',
        'class="primary"': 'class="button primary"',
        '<button id="prevBtn">': '<button id="prevBtn" class="button">',
        '<button id="nextBtn">': '<button id="nextBtn" class="button">',
        'class="detail"': 'class="panel"'
    }
    
    for old, new in js_replacements.items():
        content = content.replace(old, new)
        
    # Replace h2 sizes inside dynamic HTML
    content = content.replace("<h2>", '<h2 class="text-h3">')
    content = content.replace("<h3>", '<h3 class="text-h4">')
    
    with open("ui/workflow.html", "w", encoding="utf-8") as f:
        f.write(content)
        
if __name__ == "__main__":
    migrate_workflow()
