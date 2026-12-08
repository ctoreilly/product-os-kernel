"""Measure a pass 2 or pass 3 screen for export: every element with a data-component, its box, style and text.
Usage: python3 -I measure.py <screen.html> <out.json> [width]
Renders the screen in headless Chrome at the given width (default 1440) with #clean in the URL, so annotations hide."""
import json, os, re, shutil, subprocess, sys, tempfile, html

def find_chrome():
    """CHROME in the environment wins; then Chrome in /Applications on macOS, then google-chrome, chromium or chromium-browser on the PATH."""
    for c in (os.environ.get('CHROME'), '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
              shutil.which('google-chrome'), shutil.which('chromium'), shutil.which('chromium-browser')):
        if c and os.path.exists(c): return c
    sys.exit('measure: Chrome not found; install Google Chrome or set CHROME to its binary')

CHROME = find_chrome()
PROBE = r"""
<script>
window.addEventListener('load', function () { setTimeout(function () {
  var els = Array.prototype.slice.call(document.querySelectorAll('[data-component]')), ids = new Map(), out = [];
  els.forEach(function (e, i) { ids.set(e, i); });
  function parentId(e) { var p = e.parentElement; while (p) { if (ids.has(p)) return ids.get(p); p = p.parentElement; } return null; }
  els.forEach(function (e, i) {
    var r = e.getBoundingClientRect(), s = getComputedStyle(e), own = '';
    e.childNodes.forEach(function (n) { if (n.nodeType === 3) own += n.textContent; });
    out.push({ id: i, parent: parentId(e), code: e.getAttribute('data-component'), tag: e.tagName.toLowerCase(),
      x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height,
      visible: s.display !== 'none' && s.visibility !== 'hidden' && r.width > 0 && r.height > 0,
      bg: s.backgroundColor, bgImage: s.backgroundImage !== 'none', border: s.borderTopWidth + ' ' + s.borderTopStyle + ' ' + s.borderTopColor,
      radius: s.borderTopLeftRadius, align: s.textAlign, justify: s.justifyContent, color: s.color, font: s.fontFamily, size: s.fontSize, weight: s.fontWeight, lineHeight: s.lineHeight,
      text: e.innerText ? e.innerText.trim().slice(0, 400) : '', own: own.replace(/\s+/g, ' ').trim(),
      aria: e.getAttribute('aria-label') || '', cls: e.className && e.className.baseVal === undefined ? String(e.className) : '' });
  });
  var pre = document.createElement('script'); pre.type = 'application/json'; pre.id = 'export-measure';
  pre.textContent = JSON.stringify({ width: document.documentElement.scrollWidth, height: document.documentElement.scrollHeight, items: out });
  document.body.appendChild(pre);
}, 600); });
</script>
"""

def measure(screen, width=1440):
    screen = os.path.abspath(screen)
    src = open(screen, encoding='utf-8').read()
    base = '<base href="file://' + os.path.dirname(screen).replace(' ', '%20') + '/">'
    src = re.sub(r'<head>', '<head>' + base, src, count=1)
    src = src.replace('</body>', PROBE + '</body>') if '</body>' in src else src + PROBE
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8') as t:
        t.write(src); tmp = t.name
    try:
        dom = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
                              '--virtual-time-budget=15000', f'--window-size={width},1000', '--dump-dom', 'file://' + tmp + '#clean'],
                             capture_output=True, text=True, timeout=120).stdout
    finally:
        os.unlink(tmp)
    m = re.search(r'<script type="application/json" id="export-measure">(.*?)</script>', dom, re.S)
    if not m: sys.exit('measure: the probe did not run; check the screen loads in Chrome')
    return json.loads(html.unescape(m.group(1)))

if __name__ == '__main__':
    data = measure(sys.argv[1], int(sys.argv[3]) if len(sys.argv) > 3 else 1440)
    json.dump(data, open(sys.argv[2], 'w'), indent=0)
    print(len(data['items']), 'elements;', data['width'], 'x', data['height'])
