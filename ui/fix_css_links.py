import os
import glob

def fix_css_links():
    ui_dir = 'c:/Users/jalle/VSC/tv_merge/ui'
    html_files = glob.glob(os.path.join(ui_dir, '*.html'))
    
    for filepath in html_files:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Fix relative links to absolute root links so they work on sub-paths like /extract/
        content = content.replace('href="design-system.css?v=2"', 'href="/design-system.css?v=2"')
        content = content.replace('href="design-system.css"', 'href="/design-system.css?v=2"')
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

if __name__ == '__main__':
    fix_css_links()
