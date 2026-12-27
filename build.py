from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
html = Path('index.html').read_text()
head, script = html.split('<script>')
with ZipFile('Browser.zip','w',ZIP_DEFLATED) as z:
    for name in ['manifest.json','open.js','browser.js']:
        z.write(name)
    z.writestr('index.html',head+'<script src="browser.js"></script><script src="app.js"></script></html>')
    z.writestr('app.js',script.split('</script>')[0])
