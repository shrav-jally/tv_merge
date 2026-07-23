import os

def cache_bust():
    ui_dir = 'c:/Users/jalle/VSC/tv_merge/ui'
    for filename in os.listdir(ui_dir):
        if filename.endswith('.html'):
            filepath = os.path.join(ui_dir, filename)
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if 'href="design-system.css"' in content:
                content = content.replace('href="design-system.css"', 'href="design-system.css?v=2"')
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content)

if __name__ == '__main__':
    cache_bust()
