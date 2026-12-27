"""Check the local Rect45 mapping and the published MATLAB reference results."""
import csv
import hashlib
import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import pack_matlab


class MatlabBundleTest(unittest.TestCase):
    def test_inputs(self):
        files = pack_matlab.collect()
        for name in ("LICENSE", "licenses/CC-BY-4.0.txt"):
            self.assertEqual(files[name], (ROOT / name).read_bytes())
        self.assertIn(b"DiffuserCam-public contributors", files["USAGE.txt"])
        self.assertIn(b"external DLMD PSF is absent", files["USAGE.txt"])
        self.assertFalse(any(p.endswith((".log", ".mat", ".zip")) for p in files))
        self.assertFalse(any(p.endswith("psf.png") for p in files))
        self.assertEqual(sum(p.endswith(".m") for p in files), 13)
        self.assertEqual(sum(p.endswith(".raw") for p in files), 2)
        prefix = "assets/measured_t0045/"
        manifest = json.loads(files[prefix + "manifest.json"])
        self.assertFalse(manifest["background_removed"])
        self.assertEqual(manifest["exposure_code"], 45)
        for label in ("point", "scene"):
            spec = manifest[label]
            data = files[prefix + spec["file"]]
            self.assertEqual(hashlib.sha256(data).hexdigest(), spec["sha256"])
            self.assertEqual(len(data), 800 * 640)
        raw = np.frombuffer(files[prefix + "point.raw"], dtype=np.uint8).reshape(640, 800)
        g1 = raw[::2, 1::2].astype(np.float64)
        saved = np.load(ROOT / "data/09_Rect45/psf/Rect45_G1_uncorrected_sum1.npy",
                        allow_pickle=False)
        np.testing.assert_allclose(g1 / g1.sum(), saved, rtol=1e-13, atol=1e-16)

    def test_wrong_psf_rejected(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "psf.png"
            path.write_bytes(b"incorrect PSF")
            with self.assertRaises(ValueError):
                pack_matlab.collect(path)

    def test_full_bundle_warning(self):
        # Exercise the archive writer without downloading or shipping a real PSF.
        with TemporaryDirectory() as folder:
            psf = Path(folder) / "psf.png"
            psf.write_bytes(b"synthetic input for packaging test")
            digest = hashlib.sha256(psf.read_bytes()).hexdigest()
            errors = io.StringIO()
            with patch.object(pack_matlab, "ARCHIVED_PSF_SHA", digest), \
                    patch.object(sys, "argv", ["pack_matlab.py", "--psf", str(psf)]), \
                    patch.object(pack_matlab, "RUNS", Path(folder)), \
                    redirect_stdout(io.StringIO()), redirect_stderr(errors):
                pack_matlab.main()
            self.assertIn("PRIVATE RUN ONLY", errors.getvalue())
            with ZipFile(Path(folder) / "DiffuserCam_MATLAB_full.zip") as z:
                prefix = "DiffuserCam_MATLAB/"
                self.assertIn(b"PRIVATE RUN ONLY", z.comment)
                self.assertIn(b"PRIVATE RUN ONLY", z.read(prefix + "USAGE.txt"))
                self.assertIn(b"10.1364/OE.27.028075", z.read(prefix + "USAGE.txt"))
                for name in ("LICENSE", "licenses/CC-BY-4.0.txt"):
                    self.assertEqual(z.read(prefix + name), (ROOT / name).read_bytes())
                self.assertEqual(z.read(prefix + "assets/waller_simulation/psf/psf.png"),
                                 psf.read_bytes())

    def test_reference_metrics(self):
        examples = ROOT / "examples" / "rect45"
        with (examples / "measured_metrics.csv").open(encoding="utf-8") as f:
            rows = {row["dataset"]: row for row in csv.DictReader(f)}
        self.assertEqual(set(rows), {"scene", "point"})
        for row in rows.values():
            self.assertEqual(row["converged"], "1")
            for key in ("relative_gradient_mapping", "relative_primal_dual_gap"):
                self.assertGreaterEqual(float(row[key]), 0)
                self.assertLessEqual(float(row[key]), 1e-7)
        self.assertEqual(int(rows["scene"]["iterations"]), 4700)
        with (examples / "model_metrics.csv").open(encoding="utf-8") as f:
            sim = next(csv.DictReader(f))
        self.assertEqual(sim["converged"], "1")
        self.assertAlmostEqual(float(sim["psnr_db"]), 31.5048477, places=5)


if __name__ == "__main__":
    unittest.main()
