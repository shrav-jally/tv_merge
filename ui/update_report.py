import os

file_path = 'c:/Users/jalle/VSC/tv_merge/ui/report.html'
with open(file_path, 'r', encoding='utf-8') as f:
    html = f.read()

# CSS Variables Replacement
html = html.replace('var(--goodtext)', 'var(--positive)')
html = html.replace('var(--muted)', 'var(--ink-secondary)')
html = html.replace('var(--crit)', 'var(--negative)')
html = html.replace('var(--grid)', 'var(--line)')
html = html.replace('var(--ink2)', 'var(--ink-secondary)')

# Badge Classes Replacement in JS templates
html = html.replace('b-good', 'badge-positive')
html = html.replace('b-warn', 'badge-warning')
html = html.replace('b-crit', 'badge-negative')

new_html_start = '''<body class="bg-subtle">
<!-- Global Nav -->
<nav class="global-nav no-print">
    <a href="/" class="global-nav-brand">
        <div class="global-nav-brand-icon">T</div>
        Touchless Valuation Engine
    </a>
    <div class="global-nav-links">
        <a href="workflow.html" class="global-nav-link">Workflow & Vision</a>
        <input id="q" class="input" style="min-width:300px" list="companies" placeholder="Type a company name… e.g. Woodward" autocomplete="off">
        <datalist id="companies"></datalist>
        <button class="btn btn-primary btn-md" id="runBtn" onclick="runValuation()">Run valuation</button>
        <button class="btn btn-secondary btn-md no-print" id="rptBtn" onclick="openReport()" disabled>Full report</button>
        <button class="btn btn-secondary btn-md no-print" id="pdfBtn" onclick="window.print()" disabled>Download PDF</button>
    </div>
</nav>

<div class="page-container">
    <!-- Breadcrumb / context line -->
    <div class="breadcrumb mb-5 no-print" id="breadcrumb" style="display:none">
        <a href="/">Home</a>
        <span class="breadcrumb-separator">/</span>
        <span class="text-small" style="color:var(--ink)" id="bc-name">Valuation</span>
    </div>

    <!-- Tabs Nav -->
    <div class="tabs-nav mb-5 no-print" id="tabnav" style="display:none">
        <button class="tab-btn" data-tab="overview" onclick="showTab('overview')">Overview</button>
        <button class="tab-btn" data-tab="filters" onclick="showTab('filters')">Filters</button>
        <button class="tab-btn" data-tab="peers" onclick="showTab('peers')">Peer Analysis</button>
        <button class="tab-btn" data-tab="valuation" onclick="showTab('valuation')">Valuation</button>
        <button class="tab-btn" data-tab="validation" onclick="showTab('validation')">Validation</button>
        <button class="tab-btn" data-tab="audit" onclick="showTab('audit')">Audit Trail</button>
        <button class="tab-btn" data-tab="api" onclick="showTab('api')">API &amp; Report</button>
    </div>

    <div id="hero" class="hero page-section">
        <div class="page-header">
            <div class="page-title-area">
                <h2 class="text-display">Value an Indian MSME — audited, ranged, explained</h2>
                <p class="text-body color-ink-secondary" style="max-width: 800px;">
                    The engine screens the whole universe through a 15-control filter chain and produces a
                    ranged, confidence-scored equity valuation with a complete audit trail — downloadable as PDF.
                </p>
            </div>
        </div>

        <div class="ds-grid" style="grid-template-columns: repeat(3, 1fr); gap: var(--space-4); margin-top: var(--space-5);">
            <div class="card">
                <h3 class="text-h3 mb-2">🔎 Search the database</h3>
                <p class="text-small color-ink-secondary mb-4">
                    The company already exists in the universe — type its name in the search box above
                    and every figure comes with file-and-row lineage from the source extracts.
                </p>
                <div class="chips" style="justify-content:flex-start;margin:0" id="heroChips"></div>
            </div>
            <div class="card">
                <h3 class="text-h3 mb-2">💬 Describe your company</h3>
                <p class="text-small color-ink-secondary mb-4">
                    Not in the database? A guided intake agent asks ~12 questions — each with the theory
                    of why it matters — then values your company against database peers.
                </p>
                <button class="btn btn-primary btn-md" onclick="startIntake()">Start guided intake</button>
            </div>
            <div class="card">
                <h3 class="text-h3 mb-2">📄 Upload financial PDFs</h3>
                <p class="text-small color-ink-secondary mb-4">
                    Drop annual-report PDFs and the figures will be extracted automatically into structured data. The Touchless EWS VLM extraction layer powers this part.
                </p>
                <button class="btn btn-primary btn-md" onclick="window.location.href='/extract/'">Upload PDFs</button>
            </div>
        </div>
    </div>

    <div id="chat" style="display:none" class="chatwrap no-print page-section">
        <div class="iprog"><div class="fill" id="iprogfill" style="width:0%"></div></div>
        <div class="iproglab" id="iproglab">0 answered</div>
        <div class="chatlog" id="chatlog"></div>
        <div class="chatbar">
            <input id="chatin" class="input" placeholder="Type your answer… ('skip' for optional questions)" autocomplete="off">
            <datalist id="indlist"></datalist>
            <button class="btn btn-primary btn-md" onclick="sendIntake()">Send</button>
            <button class="btn btn-secondary btn-md" onclick="cancelIntake()">Cancel</button>
        </div>
    </div>

    <div id="enrich" class="epop no-print" style="display:none">
        <div class="ehead"><b>💬 Improve this valuation</b>
            <button onclick="closeEnrich()" title="dismiss">✕</button>
        </div>
        <div id="ebody"></div>
    </div>

    <div id="report" style="display:none" class="page-section"></div>
</div>

<!-- Global Footer -->
<footer class="global-footer no-print">
    <div class="text-small">© 2026 Touchless Valuation Engine. All rights reserved.</div>
    <div class="text-small">Confidential & Proprietary</div>
</footer>
'''

html_parts = html.split('<div class="tip" id="tip"></div>')

body_start_index = html_parts[0].find('<body>')
if body_start_index == -1:
    body_start_index = html_parts[0].find('<body ')

new_first_part = html_parts[0][:body_start_index] + new_html_start

html = new_first_part + '\n<div class="tip" id="tip"></div>' + html_parts[1]

# Also patch JS references to old classes
html = html.replace('badge border-default text-mono', 'badge badge-neutral')
html = html.replace('text-h4', 'text-h3')
html = html.replace('text-accent', '')
html = html.replace('border-accent', '')
html = html.replace('text-positive', '')
html = html.replace('border-positive', '')

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(html)
