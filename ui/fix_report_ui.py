import os
import re

def fix_report_ui():
    filepath = 'c:/Users/jalle/VSC/tv_merge/ui/report.html'
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Fix the badges container spacing so they don't overlap vertically
    content = content.replace(
        '<div class="badges">',
        '<div class="badges" style="display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 24px; align-items: center;">'
    )
    
    # Fix the overlapping button in the Equity value withheld callout
    # Put it on a new line with margin
    content = content.replace(
        '<button class="btn btn-run no-print" style="background:var(--accent);color:#fff;margin-left:10px"\n        onclick="maybeEnrich(true)">Fill missing figures in chat</button>',
        '<div style="margin-top: 12px;"><button class="btn btn-primary btn-sm no-print" onclick="maybeEnrich(true)">Fill missing figures in chat</button></div>'
    )
    # just in case it doesn't match the newlines exactly
    content = re.sub(
        r'<button class="btn btn-run no-print"[^>]*onclick="maybeEnrich\(true\)">Fill missing figures in chat</button>',
        r'<div style="margin-top: 12px;"><button class="btn btn-primary btn-sm no-print" onclick="maybeEnrich(true)">Fill missing figures in chat</button></div>',
        content,
        flags=re.IGNORECASE
    )

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    fix_report_ui()
