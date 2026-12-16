"""Exercise publication guards on small synthetic archives, offline."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from publish_unicode import NOTICES, copy_weight, checksums


class Publication(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / "output"
        self.zip = self.root / "weight.zip"
        self.data = {"family": "Sans", "weight": "Regular",
                     "sha256": sha256(b"ttcf1").hexdigest(),
                     "han_sha256": sha256(b"ttcf2").hexdigest()}

    def make(self, extra=False, second=b"ttcf2"):
        with ZipFile(self.zip, "w") as z:
            for name in NOTICES | {"Sans-LICENSE.txt"}:
                z.writestr(name, "example")
            z.writestr("coverage.tsv", "\t".join(self.data) + "\n" + "\t".join(self.data.values()) + "\n")
            z.writestr("CJKFont1UnicodeSans-Regular.ttc", b"ttcf1")
            if second:
                z.writestr("CJKFont1HanSans-Regular.ttc", second)
            if extra:
                z.writestr("../unexpected", b"invalid")

    def test_repeatable_pair(self):
        self.make()
        for _ in range(2):
            copy_weight(self.zip, self.folder, self.data)
            checksums(self.folder, self.folder.glob("*/*.ttc"))
        self.assertEqual(len((self.folder / "SHA256SUMS").read_text().splitlines()), 2)

    def test_incomplete_or_corrupt(self):
        for second in (None, b"ttcfX"):
            self.make(second=second)
            with self.assertRaises(ValueError):
                copy_weight(self.zip, self.folder, self.data)

    def test_extra(self):
        self.make(extra=True)
        with self.assertRaises(ValueError):
            copy_weight(self.zip, self.folder, self.data)

    def test_coverage(self):
        self.make()
        with self.assertRaises(ValueError):
            copy_weight(self.zip, self.folder, dict(self.data, extra="wrong"))

    def test_never_replace(self):
        self.make()
        copy_weight(self.zip, self.folder, self.data)
        path = self.folder / "Sans/CJKFont1UnicodeSans-Regular.ttc"
        path.write_bytes(b"prior version")
        with self.assertRaises(ValueError):
            copy_weight(self.zip, self.folder, self.data)
        self.assertEqual(path.read_bytes(), b"prior version")


if __name__ == "__main__":
    unittest.main()
