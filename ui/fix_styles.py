import re
import os

def fix_css():
    file_path = 'c:/Users/jalle/VSC/tv_merge/ui/design-system.css'
    with open(file_path, 'r', encoding='utf-8') as f:
        css = f.read()

    # Sticky footer
    css = css.replace(
"""body {
  font-family: var(--font-body);
  background-color: var(--paper);
  color: var(--ink);
  margin: 0;
  padding: 0;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}""",
"""body {
  font-family: var(--font-body);
  background-color: var(--paper);
  color: var(--ink);
  margin: 0;
  padding: 0;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}""")

    css = css.replace(
""".page-container {
  max-width: 1280px;
  margin: 0 auto;
  padding: var(--space-6);
  box-sizing: border-box;
}""",
""".page-container {
  max-width: 1280px;
  margin: 0 auto;
  padding: var(--space-6);
  box-sizing: border-box;
  flex: 1;
  width: 100%;
}""")

    css = css.replace(
""".global-footer {
  border-top: 1px solid var(--line);
  padding: var(--space-5) var(--space-6);
  margin-top: var(--space-8);
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: var(--ink-muted);
}""",
""".global-footer {
  border-top: 1px solid var(--line);
  padding: var(--space-5) var(--space-6);
  margin-top: auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: var(--ink-muted);
}""")

    # Make .sub text smaller and secondary color
    css += "\n.sub { font-size: 13px; color: var(--ink-secondary); font-family: var(--font-mono); margin-bottom: 4px; }\n"

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(css)

def fix_report_crowded():
    file_path = 'c:/Users/jalle/VSC/tv_merge/ui/report.html'
    with open(file_path, 'r', encoding='utf-8') as f:
        html = f.read()

    # Add margin to h1
    html = html.replace('<h1 class="text-display">', '<h1 class="text-display mb-3">')
    
    # Increase margins on cards
    html = html.replace('style="margin-top:16px"', 'style="margin-top: var(--space-5)"')
    html = html.replace('style="margin-bottom:14px"', 'style="margin-bottom: var(--space-5)"')

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(html)

if __name__ == '__main__':
    fix_css()
    fix_report_crowded()
