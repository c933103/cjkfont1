"""Verify installed font selection and Unicode text in a LibreOffice Writer PDF export.

Requires Linux Fontconfig, soffice on PATH, PyMuPDF and fontTools.
"""

import argparse
from pathlib import Path
from xml.sax.saxutils import escape
from tempfile import TemporaryDirectory
import os
import subprocess
import fitz
from fontTools.ttLib import TTFont

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("font_dir", type=Path)
root = parser.parse_args().font_dir.resolve()
fonts = sorted(p for p in root.glob("*.otf") if "Regular" in p.name or "Study" in p.name)
with TemporaryDirectory() as tmp:
    base = Path(tmp)
    (base / "fonts.conf").write_text(
        f'<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><include>/etc/fonts/fonts.conf</include><dir>{root}</dir></fontconfig>'
    )
    env = dict(os.environ, FONTCONFIG_FILE=str(base / "fonts.conf"))
    faces = []
    styles = []
    paras = []
    expected = {}
    for i, p in enumerate(fonts):
        f = TTFont(p)
        fam = f["name"].getDebugName(1)
        ps = f["name"].getDebugName(6)
        sample = (
            "骨青靑"
            if "Study" in p.name
            else "𫬷𭉝ŋɐɔɛɪɵʃʊˆ⿾㇥" if "SerifHK" in p.name else "青靖靕靗骨黃黑"
        )
        faces.append(
            f'<style:font-face style:name="f{i}" svg:font-family="&apos;{escape(fam)}&apos;"/>'
        )
        styles.append(
            f'<style:style style:name="p{i}" style:family="paragraph"><style:text-properties style:font-name="f{i}" style:font-name-asian="f{i}" style:font-name-complex="f{i}" fo:font-size="20pt" style:font-size-asian="20pt" fo:language="en" style:language-asian="zh" style:country-asian="HK"/></style:style>'
        )
        paras.append(f'<text:p text:style-name="p{i}">{sample}</text:p>')
        expected[ps] = sample
    doc = f"""<?xml version="1.0" encoding="UTF-8"?>
<office:document xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" office:mimetype="application/vnd.oasis.opendocument.text" office:version="1.3"><office:font-face-decls>{''.join(faces)}</office:font-face-decls><office:automatic-styles>{''.join(styles)}</office:automatic-styles><office:body><office:text>{''.join(paras)}</office:text></office:body></office:document>"""
    test = base / "sample.fodt"
    test.write_text(doc)
    subprocess.run(
        [
            "soffice",
            f'-env:UserInstallation={(base/"profile").as_uri()}',
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(base),
            str(test),
        ],
        env=env,
        check=True,
        capture_output=True,
        timeout=90,
    )
    pdf = fitz.open(base / "sample.pdf")
    actual = {}
    for page in pdf:
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    font = span["font"].split("+")[-1]
                    actual[font] = actual.get(font, "") + span["text"]
    print(actual, flush=True)
    embedded = {font[3].split("+")[-1] for page in pdf for font in page.get_fonts()}
    print("PDF font resources", sorted(embedded))
    assert embedded == set(expected)
    for name, sample in expected.items():
        found = [value for partial, value in actual.items() if name.startswith(partial)]
        assert found == [sample], (name, sample, found)
    print("Writer embedded all nine intended faces and preserved all sample text.")
