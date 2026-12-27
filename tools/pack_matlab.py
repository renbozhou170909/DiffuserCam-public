"""Create a portable MATLAB input bundle from a fixed list of files, offline."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
MATLAB = ROOT / "matlab"
RUNS = ROOT / "runs"
PROGRAMS = (
    "diffusercam_forward", "read_gray_block_image", "read_raw8_g1",
    "read_verified_bytes", "reconstruct_lensless", "run_diffusercam_measured",
    "run_diffusercam_model", "run_diffusercam_paper", "run_online_segment",
    "verify_matlab_run", "publish_diffusercam_results", "export_online_results",
    "smoke_test",
)
# The original experiment used a locally re-encoded PNG with identical RGB pixels.
ARCHIVED_PSF_SHA = "fc13e66d49508b81cfb3e0707ef2e377b5c14b7677a68462e9df6e5d24138142"
RAW = {"point": "point/033_rect_e045.raw", "scene": "letter/073_E_rect_e045.raw"}
LICENSES = ("LICENSE", "licenses/CC-BY-4.0.txt")
PSF_WARNING = (
    "PRIVATE RUN ONLY. This archive contains an external DLMD PSF. "
    "Keep it in your own workspace. Do not publish the ZIP or the PSF."
)


def bundle_notice(has_psf):
    if has_psf:
        scope = PSF_WARNING + "\n完整包内含外部 DLMD 标定图，仅供个人复现。请勿公开此 ZIP 或标定图。"
    else:
        scope = "Measured bundle. The external DLMD PSF is absent.\n实测包未包含外部 DLMD 标定图。"
    return (scope + """

Copyright © 2026 DiffuserCam-public contributors
MATLAB code / MATLAB 代码    Apache-2.0 (LICENSE)
RAW8, manifests and E target / RAW8、清单及 E 靶图    CC BY 4.0 (licenses/CC-BY-4.0.txt)
https://creativecommons.org/licenses/by/4.0/
The portable manifests use bundle-relative paths and record the supplied input hashes.
精简包清单使用包内相对路径，并记录所用输入文件的校验值。

Waller Lab, DiffuserCam Lensless Mirflickr Dataset (DLMD)
https://waller-lab.github.io/LenslessLearning/dataset.html
Monakhova et al., Optics Express 27, 28075–28090 (2019). https://doi.org/10.1364/OE.27.028075
The project licenses do not cover the external PSF. Keep logs, PSF arrays, PSF images
and MATLAB export archives private. Review individual outputs before sharing.
项目许可不覆盖外部 PSF。请勿直接公开日志、PSF 数组、标定图或 MATLAB 导出包。
分享单项结果前请先检查来源和隐私。
""").encode("utf-8")


def read_input(path, record):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise ValueError(f"Incorrect input checksum: {path.name}")
    return data


def manifest_bytes(record):
    return (json.dumps(record, indent=2) + "\n").encode("utf-8")


def collect(psf_path=None):
    files = {f"{name}.m": (MATLAB / f"{name}.m").read_bytes() for name in PROGRAMS}
    files.update({name: (ROOT / name).read_bytes() for name in LICENSES})
    files["USAGE.txt"] = bundle_notice(psf_path is not None)
    measured = "assets/measured_t0045/"
    simulation = "assets/waller_simulation/"
    real = json.loads((MATLAB / measured / "manifest.json").read_text(encoding="utf-8"))
    for key, rel in RAW.items():
        path = ROOT / "data" / "09_Rect45" / rel
        if (MATLAB / measured / real[key]["file"]).resolve() != path.resolve():
            raise ValueError(f"Unexpected RAW path for {key}")
        real[key]["file"] = key + ".raw"
        files[measured + key + ".raw"] = read_input(path, real[key])
    files[measured + "manifest.json"] = manifest_bytes(real)
    sim = json.loads((MATLAB / simulation / "manifest.json").read_text(encoding="utf-8"))
    target = simulation + "groundtruth/e_target.png"
    files[target] = read_input(MATLAB / target, sim["e_target"])
    if psf_path is not None:
        psf = psf_path.read_bytes()
        digest = hashlib.sha256(psf).hexdigest()
        if digest not in (sim["psf"]["sha256"], ARCHIVED_PSF_SHA):
            raise ValueError("Unexpected PSF. Use the original DLMD psf.png or the archived PNG.")
        sim["psf"].update(sha256=digest, bytes=len(psf))
        files[simulation + "psf/psf.png"] = psf
    files[simulation + "manifest.json"] = manifest_bytes(sim)
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--psf", type=Path, help="Embed your external DLMD psf.png for private simulation only")
    args = parser.parse_args()
    if args.psf is not None:
        print(PSF_WARNING, file=sys.stderr)
    files = collect(args.psf)
    tag = "full" if args.psf else "measured"
    out = RUNS / f"DiffuserCam_MATLAB_{tag}.zip"
    out.parent.mkdir(exist_ok=True)
    if out.exists():
        parser.error(f"Archive already exists. Move it before rebuilding: {out}")
    with ZipFile(out, "x", compression=ZIP_DEFLATED) as archive:
        if args.psf is not None:
            archive.comment = PSF_WARNING.encode("ascii")
        for name, data in sorted(files.items()):
            archive.writestr("DiffuserCam_MATLAB/" + name, data)
    print(f"Prepared {len(files)} files in runs/{out.name}")
    print("After extraction, enter DiffuserCam_MATLAB and run smoke_test.")
    print("For this bundle run: " + ("run_online_segment" if args.psf else "run_diffusercam_measured"))


if __name__ == "__main__":
    main()
