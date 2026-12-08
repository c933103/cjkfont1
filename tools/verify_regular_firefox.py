"""Compare installed and downloaded Regular OTFs in headless Firefox on Linux.

Run with the directory containing the nine production/study OTFs. This creates
a temporary per-user font directory and an isolated Firefox profile, serves
only the test fonts over loopback, then removes the temporary files.
"""

import argparse
import json
import os
import shutil
import subprocess
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from queue import Queue
from tempfile import TemporaryDirectory
from threading import Thread

from fontTools.ttLib import TTFont

SCRIPT = """
async function test(samples) {
  const ctx = document.querySelector('canvas').getContext('2d', {willReadFrequently:true});
  const rows = [];
  const width = ctx.canvas.width, height = 140, stride = width * height * 4;
  for (const [file, psName, text] of samples) {
    const web = new FontFace('web' + rows.length, 'url("' + file + '")');
    const local = new FontFace('installed' + rows.length, 'local("' + psName + '")');
    await Promise.all([web.load(), local.load()]);
    document.fonts.add(web);
    document.fonts.add(local);
    ctx.clearRect(0, 0, width, height * 3);
    const advances = [];
    [web.family, local.family, 'monospace'].forEach((family, i) => {
      ctx.font = '72px ' + family;
      advances.push(ctx.measureText(text).width);
      ctx.fillText(text, 12, 95 + height * i);
    });
    const pixels = ctx.getImageData(0, 0, width, 3 * height).data;
    let ink = 0, installedDifference = 0, fallbackDifference = 0;
    for (let p = 3; p < stride; p += 4) {
      ink += pixels[p];
      installedDifference += Math.abs(pixels[p] - pixels[p + stride]);
      fallbackDifference += Math.abs(pixels[p] - pixels[p + 2 * stride]);
    }
    rows.push({psName, ink, installedDifference, fallbackDifference, advances});
  }
  return rows;
}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font_dir", type=Path)
    root = parser.parse_args().font_dir.resolve()
    files = sorted(p for p in root.glob("*.otf") if p.name.endswith(("-Regular.otf", "-Study.otf")))
    if len(files) != 9:
        raise ValueError("Expected the three Regular OTFs and six Kai study OTFs")

    samples = []
    for path in files:
        with TTFont(path) as font:
            ps_name = font["name"].getDebugName(6)
        sample = "骨青靑" if "Study" in path.name else "青靖靕靗骨黃黑"
        if "SerifHK" in path.name:
            sample = "𫬷𭉝ŋɐɔɛɪɵʃʊˆ⿾㇥"
        samples.append((path.name, ps_name, sample))
    html = (
        '<!doctype html><meta charset="utf-8"><canvas width="1200" height="420"></canvas><script>'
        + SCRIPT
        + "test("
        + json.dumps(samples)
        + ")"
        + ".then(rows=>({ua:navigator.userAgent,rows})).catch(e=>({error:String(e)}))"
        + ".then(x=>fetch('/result',{method:'POST',body:JSON.stringify(x)}));</script>"
    ).encode()
    result = Queue()
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        served, profile = base / "fonts", base / "profile"
        served.mkdir()
        profile.mkdir()
        user_fonts = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "fonts"
        user_fonts.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="cjkfont1-test-", dir=user_fonts) as installed:
            for font in files:
                shutil.copyfile(font, Path(installed) / font.name)
                shutil.copyfile(font, served / font.name)
            (served / "index.html").write_bytes(html)

            class Handler(SimpleHTTPRequestHandler):
                def do_POST(self):
                    if self.path != "/result":
                        self.send_error(404)
                        return
                    result.put(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                    self.send_response(204)
                    self.end_headers()

                def log_message(self, *_):
                    pass

            with ThreadingHTTPServer(
                ("127.0.0.1", 0), partial(Handler, directory=served)
            ) as server:
                Thread(target=server.serve_forever, daemon=True).start()
                with subprocess.Popen(
                    [
                        "firefox",
                        "--headless",
                        "--no-remote",
                        "--profile",
                        str(profile),
                        f"http://127.0.0.1:{server.server_port}/",
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                ) as browser:
                    try:
                        data = result.get(timeout=60)
                    finally:
                        browser.terminate()
                        server.shutdown()
    print(data.get("ua", data))
    assert len(data["rows"]) == len(samples)
    for row in data["rows"]:
        assert row["ink"] and row["installedDifference"] == 0 and row["fallbackDifference"] > 0, row
        assert row["advances"][0] == row["advances"][1], row
        print(row["psName"], "matching ink and advance")


if __name__ == "__main__":
    main()
