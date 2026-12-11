"""
Make the pictures of the editor's help page (Getting started, /help) from the editor itself.

    python3 scripts/make_help_shots.py

Needs Playwright with Chromium (pip install playwright; playwright install chromium) and Pillow. Copies the
internal banner project (banner/Banner: Shantell Sans cut down to the word "Anulekha") to a temporary folder,
works out its pen paths there, runs the editor on it on a free port, and takes each picture in a fresh, light
browser with reduced motion (so the banner and the cards stand still). Your own projects are never opened.

Writes src/anulekha/app/help/NAME.webp (2x, for sharp screens) and puts each picture's size into the
width / height of its <img> in app/help.html. Run it again when the editor changes how a step looks.
"""
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
APP = os.path.join(ROOT, "src", "anulekha", "app")
OUT = os.path.join(APP, "help")
PAGE = os.path.join(APP, "help.html")
SCALE = 2                   # device pixels per CSS pixel
QUALITY = 86                # WebP
VIEW = {"width": 1280, "height": 800}


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def project_copy(tmp):
    """banner/Banner without its build folder, its pen paths worked out afresh (as make_banner does)."""
    sys.path.insert(0, HERE)
    from make_banner import ductus_of
    from anulekha.server import Store
    projects = os.path.join(tmp, "projects")
    shutil.copytree(os.path.join(ROOT, "banner", "Banner"), os.path.join(projects, "Banner"),
                    ignore=shutil.ignore_patterns("build"))
    ductus_of(Store(projects), "Banner")
    return projects


def serve(projects, port):
    code = "import sys; from anulekha.cli import main; main(sys.argv[1:])"
    # --native: the pictures are of a project made here (in the browser the projects would start empty)
    p = subprocess.Popen([sys.executable, "-c", code, "serve", "--native", projects, "--port", str(port)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1)
            return p
        except OSError:
            time.sleep(0.1)
    p.kill()
    raise SystemExit("the editor did not start")


def shots(base, tmp):
    """{name: png path}: each picture of the page."""
    from playwright.sync_api import sync_playwright
    out, errors = {}, []

    def snap(pg, name, clip=None, el=None):
        path = os.path.join(tmp, name + ".png")
        if el is not None:
            el.screenshot(path=path)
        else:
            pg.screenshot(path=path, clip=clip)
        out[name] = path

    def box(pg, sel):
        return pg.locator(sel).first.bounding_box()

    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport=VIEW, device_scale_factor=SCALE, color_scheme="light", reduced_motion="reduce")
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))

        # 1 the start page: the banner, the font's card, New
        pg.goto(base + "/")
        pg.wait_for_selector("#plist .teaser, #plist a", timeout=15000)
        pg.wait_for_timeout(2500)
        note = pg.locator("main p.note").last.bounding_box()
        snap(pg, "start", clip={"x": 0, "y": 0, "width": VIEW["width"], "height": note["y"] + note["height"] + 16})

        # 2 the font page, and its Writing habits
        pg.goto(base + "/#/p/Banner")
        pg.wait_for_selector("#grid .gcard", timeout=20000)
        pg.wait_for_timeout(2500)
        pg.mouse.move(2, VIEW["height"] - 2)                   # no card hovered
        snap(pg, "grid", clip={"x": 0, "y": 0, **VIEW})
        pg.get_by_role("button", name="Writing habits").click()
        pg.wait_for_selector("#rank-pop", state="visible")
        pg.wait_for_timeout(400)
        snap(pg, "habits", el=pg.locator("#rank-pop"))
        pg.keyboard.press("Escape")

        # 3 a letter picked: k, its guesses
        pg.locator(".gcard", has_text="small k").first.click()
        pg.wait_for_timeout(3500)
        pg.mouse.move(2, VIEW["height"] - 2)
        lt = box(pg, "#letter")
        snap(pg, "letter", clip={"x": lt["x"], "y": lt["y"], "width": lt["width"], "height": min(lt["height"], VIEW["height"] - lt["y"])})

        # 4 its workspace
        pg.locator(".gcard", has_text="small k").first.dblclick()
        pg.wait_for_timeout(3000)
        pg.mouse.move(2, VIEW["height"] - 2)
        snap(pg, "workspace", clip={"x": 0, "y": 0, **VIEW})
        pg.goto(base + "/#/p/Banner")
        pg.wait_for_selector("#grid .gcard", timeout=20000)
        pg.wait_for_timeout(1500)

        # 5 Put on a site
        pg.get_by_role("button", name="Put on a site…").click()
        pg.wait_for_selector("#embed[open]")
        pg.wait_for_timeout(2000)
        snap(pg, "site", el=pg.locator("#embed"))
        pg.keyboard.press("Escape")

        # 6 Try it
        pg.goto(base + "/try?project=Banner&font=ShantellSans-Light")
        pg.wait_for_timeout(5000)
        h = pg.locator("textarea").first.bounding_box()
        snap(pg, "try", clip={"x": 0, "y": 0, "width": VIEW["width"], "height": min(VIEW["height"], h["y"] + h["height"] + 170)})
        b.close()
    if errors:
        print("console errors:", *errors, sep="\n  ")
    return out


def save(pngs):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    sizes = {}
    for name, path in pngs.items():
        im = Image.open(path).convert("RGB")
        dest = os.path.join(OUT, name + ".webp")
        im.save(dest, "WEBP", quality=QUALITY, method=6)
        sizes[name] = (round(im.width / SCALE), round(im.height / SCALE))
        print(f"{dest}: {sizes[name][0]} x {sizes[name][1]}, {os.path.getsize(dest) // 1024} KB")
    # each <img src="help/NAME.webp" ... width height> gets the picture's own size (the page lays out before it loads)
    with open(PAGE, encoding="utf-8") as f:
        html = f.read()
    for name, (w, h) in sizes.items():
        html, n = re.subn(r'(<img src="help/%s\.webp"[^>]*?) width="\d+" height="\d+"' % re.escape(name),
                          r'\1 width="%d" height="%d"' % (w, h), html)
        if not n:
            print(f"help.html has no <img> for {name}")
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(html)
    for old in os.listdir(OUT):
        if old.rsplit(".", 1)[0] not in sizes:
            print(f"not made any more (remove it?): {os.path.join(OUT, old)}")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        projects = project_copy(tmp)
        port = free_port()
        server = serve(projects, port)
        try:
            pngs = shots(f"http://127.0.0.1:{port}", tmp)
        finally:
            server.kill()
        save(pngs)


if __name__ == "__main__":
    main()
