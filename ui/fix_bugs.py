import re

def fix_report():
    file_path = 'c:/Users/jalle/VSC/tv_merge/ui/report.html'
    with open(file_path, 'r', encoding='utf-8') as f:
        html = f.read()

    missing_css = """
/* Missing layout and component utilities restored */
.tab { display: none; }
.tab.active { display: block; }

.grid { display: grid; gap: var(--space-4); }
.g4 { grid-template-columns: repeat(4, 1fr); }
.g2 { grid-template-columns: repeat(2, 1fr); }

.tile {
    background-color: var(--surface-sunk);
    border-radius: var(--radius-md);
    padding: var(--space-4);
    display: flex;
    flex-direction: column;
}
.tile .k { font-size: 12px; text-transform: uppercase; color: var(--ink-secondary); font-weight: 500; margin-bottom: var(--space-1); }
.tile .v { font-size: 28px; font-weight: 400; font-family: var(--font-display); color: var(--ink); line-height: 1.1; }
.tile .s { font-size: 13px; color: var(--ink-muted); margin-top: var(--space-1); font-family: var(--font-mono); }

/* Peer Cards */
.pcard { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius-md); margin-bottom: var(--space-4); padding: var(--space-4); }
.pcard-head { display: flex; justify-content: space-between; border-bottom: 1px solid var(--line); padding-bottom: var(--space-3); margin-bottom: var(--space-3); }
.pcard-head .nm { font-size: 16px; font-weight: 600; color: var(--ink); }
.pcard-head .sub { font-size: 13px; color: var(--ink-secondary); }
.matchpct { text-align: right; }
.matchpct .big { font-size: 24px; font-weight: 400; font-family: var(--font-display); color: var(--accent); }
.matchpct .s { font-size: 12px; color: var(--ink-muted); }
.pcols { display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-5); }
.pwhy { margin-top: var(--space-4); font-size: 13px; color: var(--ink-secondary); padding: var(--space-3); background: var(--surface-sunk); border-radius: var(--radius-md); }

/* Dimension Tracks */
.cb { display: grid; align-items: center; gap: var(--space-2); font-size: 13px; }
.cb .lab { color: var(--ink-secondary); }
.cb .val { text-align: right; font-family: var(--font-mono); }
.track { background: var(--line); height: 6px; border-radius: 3px; overflow: hidden; }
.track .fill { background: var(--accent); height: 100%; }

/* Print Overrides */
.printhead { display: none; }
@media print {
    body { background: white !important; }
    .global-nav, .breadcrumb, .tabs-nav { display: none !important; }
    .page-container { padding: 0 !important; }
    .printhead { display: block; margin-bottom: 20px; font-size: 10px; color: #999; border-bottom: 1px solid #ddd; padding-bottom: 5px; }
    .tab { display: block !important; page-break-inside: avoid; margin-bottom: 30px; }
    .card { border: none !important; padding: 0 !important; }
}
"""
    if '.tab.active' not in html:
        html = html.replace('</style>', missing_css + '\n</style>')

    html = html.replace('''<button class="btn btn-primary btn-md" onclick="window.location.href='/extract/'">Upload PDFs</button>''',
                        '''<button class="btn btn-primary btn-md" onclick="window.location.href='/extraction.html'">Upload PDFs</button>''')
    
    html = html.replace('<h1>Comparable Company Analysis', '<h1 class="text-display">Comparable Company Analysis')

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(html)


def fix_index():
    file_path = 'c:/Users/jalle/VSC/tv_merge/ui/index.html'
    with open(file_path, 'r', encoding='utf-8') as f:
        html = f.read()

    old_msg = """let msg = `I couldn't find <strong>${val}</strong> in our listed universe, meaning it is an Unlisted MSME.<br><br>How would you like to provide the financial data?`;
                msg += `<div class="flex-col gap-2" style="margin-top: var(--space-2)">
                            <button class="btn btn-secondary btn-sm" onclick="window.location.href='/extraction.html?q=${encodeURIComponent(val)}'" style="justify-content: flex-start;">
                                Upload Financials (PDF)
                            </button>
                            <button class="btn btn-secondary btn-sm" onclick="window.location.href='/workflow.html?intake=true&q=${encodeURIComponent(val)}'" style="justify-content: flex-start;">
                                View Agentic Flow
                            </button>
                        </div>`;"""

    new_msg = """let msg = `I couldn't find <strong>${val}</strong> in our listed universe, meaning it is an Unlisted MSME.<br><br>How would you like to provide the financial data?`;
                msg += `<div class="flex-col gap-2" style="margin-top: var(--space-2)">
                            <button class="btn btn-secondary btn-sm" onclick="window.location.href='/extraction.html?q=${encodeURIComponent(val)}'" style="justify-content: flex-start;">
                                Upload Financials (PDF)
                            </button>
                            <button class="btn btn-secondary btn-sm" onclick="window.location.href='/report.html?intake=true&q=${encodeURIComponent(val)}'" style="justify-content: flex-start;">
                                Enter manually (Guided Intake)
                            </button>
                        </div>`;"""
    
    html = html.replace(old_msg, new_msg)

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(html)


def fix_workflow():
    file_path = 'c:/Users/jalle/VSC/tv_merge/ui/workflow.html'
    with open(file_path, 'r', encoding='utf-8') as f:
        html = f.read()

    # Wire `#playBtnHeader`
    if "document.getElementById('playBtnHeader').addEventListener('click', () => {" not in html:
        # replace the existing playBtn listener
        html = html.replace("document.getElementById('playBtn').addEventListener('click', () => {", 
                            "const togglePlay = () => {")
        
        html = html.replace("    });\n\n    // Auto start", 
                            "    };\n    document.getElementById('playBtn').addEventListener('click', togglePlay);\n    document.getElementById('playBtnHeader').addEventListener('click', togglePlay);\n\n    // Auto start")

    # Fix flowchart colors
    html = html.replace("getComputedStyle(document.body).getPropertyValue('--bg-subtle')", "'#F4F2EE'")
    html = html.replace("getComputedStyle(document.body).getPropertyValue('--bg-surface')", "'#FFFFFF'")
    html = html.replace("getComputedStyle(document.body).getPropertyValue('--bg-main')", "'#FBFAF8'")
    
    html = html.replace("getComputedStyle(document.body).getPropertyValue('--surface-sunk')", "'#F4F2EE'")
    html = html.replace("getComputedStyle(document.body).getPropertyValue('--surface')", "'#FFFFFF'")
    html = html.replace("getComputedStyle(document.body).getPropertyValue('--paper')", "'#FBFAF8'")

    html = html.replace("getComputedStyle(document.body).getPropertyValue('--accent')", "'#86BC25'")
    html = html.replace("getComputedStyle(document.body).getPropertyValue('--positive')", "'#1B6B4A'")
    html = html.replace("getComputedStyle(document.body).getPropertyValue('--negative')", "'#9B2C2C'")
    html = html.replace("getComputedStyle(document.body).getPropertyValue('--warning')", "'#8A6D1F'")

    html = html.replace("getComputedStyle(document.body).getPropertyValue('--border-dim')", "'#E3E0DA'")
    html = html.replace("getComputedStyle(document.body).getPropertyValue('--text-dim')", "'#7B838C'")
    html = html.replace("getComputedStyle(document.body).getPropertyValue('--text-main')", "'#14181C'")
    
    html = html.replace("getComputedStyle(document.body).getPropertyValue('--')", "'#E3E0DA'")

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(html)

if __name__ == '__main__':
    fix_report()
    fix_index()
    fix_workflow()
