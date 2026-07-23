import re
import sys

def process(content):
    # 1. Remove inline styles for duplicates
    content = re.sub(r'\.callout \{[^\}]+\}', '', content)
    content = re.sub(r'\.co-good \{[^\}]+\}', '', content)
    content = re.sub(r'\.co-warn \{[^\}]+\}', '', content)
    content = re.sub(r'\.co-info \{[^\}]+\}', '', content)
    content = re.sub(r'\.explain \{[^\}]+\}', '', content)
    content = re.sub(r'\.epop \{[^\}]+\}', '', content)
    content = re.sub(r'\.epop \.ehead \{[^\}]+\}', '', content)
    content = re.sub(r'\.epop \.ehead button \{[^\}]+\}', '', content)
    content = re.sub(r'\.epop \.eq b \{[^\}]+\}', '', content)
    content = re.sub(r'\.epop \.ewhy \{[^\}]+\}', '', content)
    content = re.sub(r'\.epop \.eprog \{[^\}]+\}', '', content)
    content = re.sub(r'\.chatwrap \{[^\}]+\}', '', content)
    content = re.sub(r'\.iprog \{[^\}]+\}', '', content)
    content = re.sub(r'\.iprog \.fill \{[^\}]+\}', '', content)
    content = re.sub(r'\.iproglab \{[^\}]+\}', '', content)
    content = re.sub(r'\.chatlog \{[^\}]+\}', '', content)
    content = re.sub(r'\.chatbar \{[^\}]+\}', '', content)
    content = re.sub(r'\.pcard \{[^\}]+\}', '', content)
    content = re.sub(r'\.pcard-head \{[^\}]+\}', '', content)
    content = re.sub(r'\.pcard-head \.rank \{[^\}]+\}', '', content)
    content = re.sub(r'\.pcols \{[^\}]+\}', '', content)
    content = re.sub(r'@media\(max-width:900px\)\{ \.pcols \{[^\}]+\} \}', '', content)
    content = re.sub(r'\.mini \{[^\}]+\}', '', content)
    content = re.sub(r'\.mini td \{[^\}]+\}', '', content)
    content = re.sub(r'\.mini td:last-child \{[^\}]+\}', '', content)
    content = re.sub(r'\.pwhy \{[^\}]+\}', '', content)
    content = re.sub(r'\.cb \{[^\}]+\}', '', content)
    content = re.sub(r'\.cb \.lab \{[^\}]+\}', '', content)
    content = re.sub(r'\.cb \.val \{[^\}]+\}', '', content)
    content = re.sub(r'\.track \{[^\}]+\}', '', content)
    content = re.sub(r'\.fill \{[^\}]+\}', '', content)
    content = re.sub(r'\.options \{[^\}]+\}', '', content)
    content = re.sub(r'@media\(max-width:860px\)\{ \.options \{[^\}]+\} \}', '', content)

    # Convert JS tables to data-tables
    content = re.sub(r'<table class="mini">', r'<div class="data-table-wrapper"><table class="data-table compact">', content)
    content = re.sub(r'<table class="data-table compact">([\s\S]*?)</table>', r'<table class="data-table compact">\1</table></div>', content)
    content = re.sub(r'<table[^>]*>', r'<div class="data-table-wrapper"><table class="data-table">', content)
    content = re.sub(r'</table>', r'</table></div>', content)
    
    # Fix double wrappers if any
    content = re.sub(r'<div class="data-table-wrapper"><div class="data-table-wrapper">', r'<div class="data-table-wrapper">', content)
    content = re.sub(r'</table></div></div>', r'</table></div>', content)

    # Convert td to td class="num-col" if it contains alignment logic or is last child in JS
    content = re.sub(r'<td style="text-align:right">', r'<td class="num-col">', content)
    content = re.sub(r'<td align="right">', r'<td class="num-col">', content)
    content = re.sub(r'<th align="right">', r'<th class="num-col">', content)

    # Convert pcard to card
    content = re.sub(r'<div class="pcard">', r'<div class="card mb-4">', content)

    # Header modification
    header_html = """
<!-- Global Nav -->
<nav class="global-nav no-print">
    <a href="/" class="global-nav-brand">
        <div class="global-nav-brand-icon">T</div>
        Touchless Valuation Engine
    </a>
    <div class="global-nav-links">
        <input id="q" class="input" style="width: 250px;" list="companies" placeholder="Type a company name..." autocomplete="off">
        <datalist id="companies"></datalist>
        <button class="btn btn-secondary btn-sm no-print" id="runBtn" onclick="runValuation()">Run</button>
        <button class="btn btn-primary btn-sm no-print" id="pdfBtn" onclick="window.print()" disabled>Download PDF</button>
    </div>
</nav>

<div class="page-container">
<!-- Breadcrumb -->
<div class="breadcrumb mb-5 no-print" id="breadcrumb" style="display:none">
  <a href="/">Home</a><span class="breadcrumb-separator">/</span><a href="/">Valuation Engine</a><span class="breadcrumb-separator">/</span><span id="bc-name" class="color-ink">Report</span>
</div>

<div class="page-header" id="page-header" style="display:flex">
    <div class="page-title-area">
        <h1 class="text-display" id="pageTitle">Valuation Report</h1>
    </div>
    <div>
        <button class="btn btn-secondary btn-md no-print" onclick="window.print()">Export Report</button>
    </div>
</div>
"""
    # Just replacing the existing nav block and breadcrumb
    content = re.sub(r'<nav class="global-nav no-print">[\s\S]*?<div class="breadcrumb mb-5 no-print" id="breadcrumb" style="display:none">[\s\S]*?</div>', header_html, content)

    # Convert callout to panel
    content = re.sub(r'class="callout co-good"', r'class="panel mb-3" style="border: 1px solid var(--positive); background: var(--positive-weak);"', content)
    content = re.sub(r'class="callout co-warn"', r'class="panel mb-3" style="border: 1px solid var(--warning); background: var(--warning-weak);"', content)
    content = re.sub(r'class="callout co-info"', r'class="panel mb-3" style="border: 1px solid var(--accent); background: var(--accent-weak);"', content)
    content = re.sub(r'class="callout"', r'class="panel mb-3"', content)

    # Metric blocks replacements
    # Replaces the `cb` logic with `metric-block` inside JS
    content = content.replace('<div class="cb"><div class="lab">${lab}</div><div class="track"><div class="fill" style="width:${pct(val,0)}"></div></div><div class="val">${num(val)}</div></div>',
        '<div class="flex gap-2 align-center mb-2"><div class="text-caption color-ink-secondary" style="width: 150px;">${lab}</div><div style="flex:1; height: 8px; background: var(--surface-sunk); border-radius: 4px; overflow: hidden;"><div style="height: 100%; background: var(--accent); width:${pct(val,0)}"></div></div><div class="text-mono num-col" style="width: 60px;">${num(val)}</div></div>')

    return content

with open('c:/Users/jalle/VSC/tv_merge/ui/report.html', 'r', encoding='utf-8') as f:
    text = f.read()

new_text = process(text)
with open('c:/Users/jalle/VSC/tv_merge/ui/report.html', 'w', encoding='utf-8') as f:
    f.write(new_text)

print("Migration script executed.")
