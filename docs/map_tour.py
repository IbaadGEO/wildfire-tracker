"""Record a looping tour of risk_map.html: world view, zoom to the top-scored fire, open its popup, zoom out.

Run from the repo root after score_live.py:  python docs/map_tour.py
Needs `pip install playwright` and Microsoft Edge (or `playwright install chromium` and drop channel=).
"""
import io
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

OUT = Path("docs/media/map_tour.gif")
W, H, MS = 960, 540, 90  # frame size and duration

JS = """
window.M = Object.values(window).find(v => v instanceof L.Map);
M.options.zoomSnap = 0;
M._fadeAnimated = false;  // no half-faded tiles in a frame
window.TILES = Object.values(M._layers).find(l => l instanceof L.TileLayer);
const pins = [];
M.eachLayer(l => { if (l instanceof L.CircleMarker && l.getPopup() && l.options.color === '#E8447A')
  pins.push([+(l.getPopup().getContent().textContent || String(l.getPopup().getContent())).match(/score: ([\\d.]+)/)[1], l]); });
pins.sort((a, b) => b[0] - a[0]);
window.T = pins[0][1];
const b = L.latLngBounds([]); M.eachLayer(l => { if (l instanceof L.CircleMarker) b.extend(l.getLatLng()); });
M.fitBounds(b, {padding: [20, 20], animate: false});
const c = document.createElement('div');
c.id = 'cur';
c.style.cssText = 'position:absolute;z-index:1000;pointer-events:none;width:22px;height:22px;left:-50px;top:-50px';
c.innerHTML = '<svg viewBox="0 0 22 22" width="22" height="22"><path d="M3 2l14 9-6 1.5 3.5 6.5-2.5 1.3-3.5-6.6L4 18z" fill="#fff" stroke="#111" stroke-width="1.3"/></svg>';
document.body.appendChild(c);
const r = document.createElement('div');
r.id = 'ring';
r.style.cssText = 'position:absolute;z-index:999;pointer-events:none;border:2px solid #E8447A;border-radius:50%;opacity:0';
document.body.appendChild(r);
[T.getLatLng().lat, T.getLatLng().lng, M.getCenter().lat, M.getCenter().lng, M.getZoom()]
"""


def ease(t):
    return t * t * (3 - 2 * t)


def main():
    frames = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": W, "height": H})
        page.goto(Path("risk_map.html").resolve().as_uri())
        page.wait_for_timeout(2500)
        tlat, tlon, clat, clon, z0 = page.evaluate(JS)
        z1 = 7.5

        def shot(n=1):
            img = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
            frames.extend([img] * n)

        def view(lat, lon, z):
            page.evaluate(f"M.setView([{lat},{lon}],{z},{{animate:false}})")
            page.wait_for_function("!TILES.isLoading()", timeout=15000)
            page.wait_for_timeout(60)

        def fly(a, b, n):
            for i in range(1, n + 1):
                t = ease(i / n)
                view(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
                shot()

        def cursor(x, y):
            page.evaluate(f"Object.assign(document.getElementById('cur').style,{{left:'{x}px',top:'{y}px'}})")

        view(clat, clon, z0)
        page.wait_for_timeout(1500)
        shot(18)
        fly((clat, clon, z0), (tlat, tlon, z0), 14)  # pan at world zoom, then zoom in place
        fly((tlat, tlon, z0), (tlat, tlon, z1), 22)
        page.wait_for_timeout(1500)
        shot(4)
        tx, ty = page.evaluate("(()=>{const q=M.latLngToContainerPoint(T.getLatLng());return [q.x,q.y]})()")
        sx, sy = W * 0.78, H * 0.85
        for i in range(1, 13):
            t = ease(i / 12)
            cursor(sx + (tx - sx) * t - 3, sy + (ty - sy) * t - 2)
            shot()
        for k in range(1, 6):  # click ripple
            d = 10 + k * 7
            page.evaluate(f"Object.assign(document.getElementById('ring').style,{{left:'{tx-d/2}px',top:'{ty-d/2}px',"
                          f"width:'{d}px',height:'{d}px',opacity:'{1-k/6}'}})")
            if k == 2:
                page.evaluate("T.openPopup()")
                page.wait_for_timeout(300)
            shot()
        page.evaluate("document.getElementById('ring').style.opacity=0")
        shot(34)
        page.evaluate("M.closePopup(); document.getElementById('cur').style.left='-50px'")
        shot(3)
        fly((tlat, tlon, z1), (tlat, tlon, z0), 22)
        fly((tlat, tlon, z0), (clat, clon, z0), 14)
        browser.close()

    assert len(frames) > 100, len(frames)
    # one shared palette keeps the GIF small and stops colours flickering between frames
    small = [f.resize((800, 450), Image.LANCZOS) for f in frames]
    # built from the wide and close views plus blocks of the marker colours, or the pink averages away to brown
    sheet = Image.new("RGB", (800, 1100), "#E8447A")
    sheet.paste("#3A1C2B", (400, 900, 800, 1100))
    sheet.paste(small[0], (0, 0))
    sheet.paste(small[len(small) // 2], (0, 450))
    pal = sheet.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    gif = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in small]
    gif[0].save(OUT, save_all=True, append_images=gif[1:], duration=MS, loop=0, optimize=True)
    print(OUT, len(frames), "frames", OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
