import re
import os

def fix_workflow():
    file_path = 'c:/Users/jalle/VSC/tv_merge/ui/workflow.html'
    with open(file_path, 'r', encoding='utf-8') as f:
        html = f.read()

    # Fix syntax error
    html = html.replace('''    const togglePlay = () => {
      if (timer) stopPlay();
      else startPlay();
    });''', 
'''    const togglePlay = () => {
      if (timer) stopPlay();
      else startPlay();
    };
    
    document.getElementById('playBtn').addEventListener('click', togglePlay);
    document.getElementById('playBtnHeader').addEventListener('click', togglePlay);
''')

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(html)

def fix_report():
    file_path = 'c:/Users/jalle/VSC/tv_merge/ui/report.html'
    with open(file_path, 'r', encoding='utf-8') as f:
        html = f.read()

    html = html.replace("'/extraction.html'", "'/extract/'")
    
    # Fix layout pushing footer to bottom
    if '.page-container { min-height: 100vh;' not in html:
        html = html.replace('.page-container {', '.page-container { min-height: 100vh; display: flex; flex-direction: column; ')

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(html)

def fix_index():
    file_path = 'c:/Users/jalle/VSC/tv_merge/ui/index.html'
    with open(file_path, 'r', encoding='utf-8') as f:
        html = f.read()

    html = html.replace("'/extraction.html?q=", "'/extract/?q=")

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(html)

if __name__ == '__main__':
    fix_workflow()
    fix_report()
    fix_index()
