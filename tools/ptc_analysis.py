"""Recompute measured dark levels, exposure response and PTC from the two gain series."""
import argparse
import json
from pathlib import Path
import numpy as np
from analyze_raw8 import load_frame
BASE = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--data', type=Path, required=True)
parser.add_argument('--out', type=Path, default=BASE / 'runs/PTC')
opts = parser.parse_args()
DARK = opts.data / 'dark'
SCAN = opts.data / 'flat'
OUT = opts.out
OUT.mkdir(parents=True, exist_ok=False)
ROWS, COLS = slice(192, 448), slice(272, 528)

GAINS = [('g00', 0, 'low 1x'), ('g03', 3, 'high 3.69x')]
SCAN_GROUPS = {
    'g00': [('g00_e003', 3), ('g00_e006', 6), ('g00_e010', 10), ('g00_e015', 15), ('g00_e020', 20),
            ('g00_e026', 26), ('g00_e032', 32), ('g00_e038', 38), ('g00_e050', 50), ('g00_e080', 80)],
    'g03': [('g03_e002', 2), ('g03_e003', 3), ('g03_e004r', 4), ('g03_e005', 5), ('g03_e006', 6),
            ('g03_e008', 8), ('g03_e010', 10), ('g03_e012', 12), ('g03_e014', 14), ('g03_e022', 22)],
}

def load_roi_g1(p):
    raw, meta, info = load_frame(p.with_suffix('.json'))
    if info['sha256'] != meta['sha256'] or raw.shape != (640, 800):
        raise ValueError(p)
    return raw[ROWS, COLS][0::2, 1::2]

def group_frames(folder, label):
    files = sorted(folder.glob(label + '_f*.raw'))
    if not files and label == 'g03_e004r':
        # An uninterrupted new scan has the original label, with no retry suffix.
        files = sorted(folder.glob('g03_e004_f*.raw'))
    assert len(files) == 3, (label, len(files))
    return np.stack([load_roi_g1(f).astype(np.float64) for f in files])

def temporal_var(stack):
    d = stack[0] - stack[1]
    return float(np.mean(d * d) / 2.0)

results = {'roi': {'raw_rows': [192, 448], 'raw_cols': [272, 528], 'g1_pixels': 128 * 128},
           'gains': {}}

# --- dark ---
dark_stats = {}
for tag, gidx, gname in GAINS:
    files = sorted(DARK.glob(f'{tag}_dark_e000_f*.raw'))
    assert len(files) == 6, (tag, len(files))
    stack = np.stack([load_roi_g1(f).astype(np.float64) for f in files])
    mu = float(stack.mean())
    var = float(np.mean([np.mean((stack[i] - stack[i + 1]) ** 2) / 2.0 for i in range(len(files) - 1)]))
    dark_stats[tag] = {'b0_DN': mu, 'sigma_dark_DN': float(np.sqrt(var)), 'var_dark_DN2': var,
                       'zero_fraction': float((stack == 0).mean()), 'frames': len(files)}
    print(f'dark {tag}: b0={mu:.3f} DN sigma={np.sqrt(var):.4f} DN zero_frac={(stack==0).mean():.4f}')

# --- scan ---
for tag, gidx, gname in GAINS:
    rows = []
    for label, code in SCAN_GROUPS[tag]:
        stack = group_frames(SCAN, label)
        mu_abs = float(stack.mean())
        mu_sig = mu_abs - dark_stats[tag]['b0_DN']
        sat_frac = float((stack >= 255).mean())
        sigma2 = temporal_var(stack)
        rows.append({'label': label, 'exposure_code': code, 'mu_abs_DN': mu_abs, 'mu_signal_DN': mu_sig,
                     'variance_DN2': sigma2, 'sigma_DN': float(np.sqrt(sigma2)),
                     'saturated_fraction': sat_frac,
                     'frame_means_DN': [float(v) for v in stack.mean(axis=(1, 2))]})
    lin = [r for r in rows if r['saturated_fraction'] < 0.002]
    codes = np.array([r['exposure_code'] for r in lin]); mus = np.array([r['mu_abs_DN'] for r in lin])
    A = np.vstack([codes, np.ones_like(codes)]).T
    slope, intercept = np.linalg.lstsq(A, mus, rcond=None)[0]
    pred = A @ np.array([slope, intercept])
    r2 = 1 - np.sum((mus - pred) ** 2) / np.sum((mus - mus.mean()) ** 2)
    mu_sat_pre = 255.0 - dark_stats[tag]['b0_DN']
    pts = [r for r in lin if 15 < r['mu_signal_DN'] < 0.9 * mu_sat_pre]
    x = np.array([r['mu_signal_DN'] for r in pts]); yv = np.array([r['variance_DN2'] for r in pts])
    K = float(np.sum((x - x.mean()) * (yv - yv.mean())) / np.sum((x - x.mean()) ** 2))
    intercept_v = float(yv.mean() - K * x.mean())
    sigma_r = float(np.sqrt(max(intercept_v, 0.0)))
    # quadratic (flicker) diagnostic fit: var = a + K*mu + c*mu^2
    Aq = np.vstack([np.ones_like(x), x, x * x]).T
    aq, Kq, cq = np.linalg.lstsq(Aq, yv, rcond=None)[0]
    lin_resid = yv - (K * x + intercept_v)
    mu_sat = 255.0 - dark_stats[tag]['b0_DN']
    w_eff = float(mu_sat / K) if K > 0 else None
    results['gains'][tag] = {'name': gname, 'gain_index': gidx, 'dark': dark_stats[tag],
                             'rows': rows, 'linear_segment': [r['label'] for r in lin],
                             'linearity_R2': float(r2), 'mu_slope_DN_per_code': float(slope),
                             'K_DN_per_e': K, 'e_per_DN': float(1 / K) if K > 0 else None,
                             'sigma_r_from_intercept_DN': sigma_r,
                             'fit_points_used': [r['label'] for r in pts],
                             'fit_residuals_DN2': [float(v) for v in lin_resid],
                             'quadratic_flicker_fit': {'a_DN2': float(aq), 'K_DN_per_e': float(Kq), 'c_DN_per_e2': float(cq)},
                             'sigma_dark_from_dark_frames_DN': dark_stats[tag]['sigma_dark_DN'],
                             'saturation_signal_DN': float(mu_sat), 'W_eff_e': w_eff}
    print(f"{tag}: R2={r2:.5f} K={K:.5f} DN/e- ({1/K:.2f} e-/DN) sigma_r={sigma_r:.3f} DN W_eff={w_eff:.0f} e-")

(OUT / 'ptc_results.json').write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding='utf-8')

lines = ['gain,label,exposure_code,mu_abs_DN,mu_signal_DN,sigma_DN,variance_DN2,saturated_fraction']
for tag in ('g00', 'g03'):
    for r in results['gains'][tag]['rows']:
        lines.append(','.join([tag, r['label'], str(r['exposure_code']), f"{r['mu_abs_DN']:.3f}",
                               f"{r['mu_signal_DN']:.3f}", f"{r['sigma_DN']:.4f}", f"{r['variance_DN2']:.4f}",
                               f"{r['saturated_fraction']:.4f}"]))
(OUT / 'ptc_summary.csv').write_text('\n'.join(lines) + '\n', encoding='utf-8')

# --- figures ---
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
colors = {'g00': 'tab:blue', 'g03': 'tab:red'}
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), layout='constrained')
for tag, gidx, gname in GAINS:
    g = results['gains'][tag]
    rows = [r for r in g['rows'] if r['saturated_fraction'] < 0.05]
    mu = np.array([r['mu_signal_DN'] for r in rows]); v = np.array([r['variance_DN2'] for r in rows])
    axes[0].plot(mu, v, 'o-', color=colors[tag], label=f'{tag} ({gname})', ms=4)
    xf = np.linspace(0, mu.max() * 1.05, 50)
    axes[0].plot(xf, g['sigma_dark_from_dark_frames_DN'] ** 2 + g['K_DN_per_e'] * xf, '--', color=colors[tag],
                 label=f"fit K={g['K_DN_per_e']:.4f} DN/e-, σr={g['sigma_r_from_intercept_DN']:.2f} DN")
axes[0].set_xlabel('signal mu_y [DN]'); axes[0].set_ylabel('temporal variance [DN^2]')
axes[0].set_title('PTC: variance vs signal (linear segment)'); axes[0].legend(fontsize=8); axes[0].grid(alpha=.3)
for tag, gidx, gname in GAINS:
    g = results['gains'][tag]
    codes = [r['exposure_code'] for r in g['rows']]; mus = [r['mu_abs_DN'] for r in g['rows']]
    axes[1].plot(codes, mus, 'o-', color=colors[tag], label=f'{tag} ({gname})', ms=4)
axes[1].set_xlabel('exposure code'); axes[1].set_ylabel('ROI mean [DN]')
axes[1].set_title('Exposure response (incl. saturation points)'); axes[1].legend(fontsize=8); axes[1].grid(alpha=.3)
fig.savefig(OUT / 'ptc_curves.png', dpi=160); plt.close(fig)
