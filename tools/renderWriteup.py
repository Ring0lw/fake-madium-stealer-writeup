# renderWriteup.py
# Made by Ring0 at 2026-12-20
# Updated at 2026-12-20

import sys, os, re, base64, html
import markdown
from pygments.formatters import HtmlFormatter

PAGE_CSS = '''
:root { color-scheme: dark; }
* { box-sizing: border-box; }
body { margin: 0; background: #0d0d10; color: #d6d6dc; font: 16px/1.6 "JetBrains Mono", "Cascadia Code", ui-monospace, Menlo, Consolas, monospace; }
main { max-width: 940px; margin: 0 auto; padding: 48px 24px 96px; }
h1 { font-size: 30px; margin: 0 0 28px; color: #f2f2f5; }
h2 { font-size: 21px; margin: 56px 0 14px; padding-top: 18px; border-top: 1px solid #26262d; color: #9be28f; }
h3 { font-size: 17px; margin: 34px 0 10px; color: #f2f2f5; }
p { margin: 12px 0; }
ul { padding-left: 22px; margin: 12px 0; }
li { margin: 5px 0; }
a { color: #7fb7ff; }
img { max-width: 100%; height: auto; display: block; margin: 20px 0; border: 1px solid #26262d; border-radius: 6px; }
code { background: #1a1a20; padding: 1px 5px; border-radius: 4px; font-size: 14px; color: #e8c27a; overflow-wrap: anywhere; }
pre { background: #14141a; border: 1px solid #26262d; border-radius: 6px; padding: 14px 16px; overflow-x: auto; font-size: 13px; line-height: 1.5; }
pre code { background: none; padding: 0; color: inherit; font-size: inherit; overflow-wrap: normal; }
table { border-collapse: collapse; margin: 18px 0; display: block; overflow-x: auto; font-size: 14px; }
th, td { border: 1px solid #26262d; padding: 7px 12px; text-align: left; white-space: nowrap; }
th { background: #14141a; color: #f2f2f5; }
.codehilite { background: none; }
'''

def inlineImages(page, baseDir):
    def bake(match):
        path = os.path.join(baseDir, match.group(1))
        blob = base64.b64encode(open(path, 'rb').read()).decode()
        return 'src="data:image/png;base64,' + blob + '"'
    return re.sub(r'src="([^"]+\.png)"', bake, page)

def bakePage(sourcePath, outPath):
    text = open(sourcePath, encoding='utf-8').read()
    title = text.split('\n', 1)[0].lstrip('# ').strip()
    body = markdown.markdown(text, extensions=['fenced_code', 'tables', 'codehilite', 'sane_lists'], extension_configs={'codehilite': {'guess_lang': False}})
    style = PAGE_CSS + HtmlFormatter(style='monokai').get_style_defs('.codehilite').replace('background: #272822;', '')
    page = '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>' + html.escape(title) + '</title>\n<style>' + style + '</style>\n</head>\n<body>\n<main>\n' + body + '\n</main>\n</body>\n</html>\n'
    page = inlineImages(page, os.path.dirname(os.path.abspath(sourcePath)))
    open(outPath, 'w', encoding='utf-8').write(page)
    print('[+] ' + outPath)
    print('[*] bytes ' + str(len(page)))

if __name__ == '__main__':
    bakePage(sys.argv[1], sys.argv[2])
