# Local 3D Pattern Geometry & Physics Escalation Reference

## 1. Why Pure Local 3D Geometry Works for Most Parameter Sweeps

When drafting 2D patterns, patternmakers frequently need to pick one numeric parameter (`spread_ratio`, `pleat_intake_cm`, `strip_gather_ratio`, or `hem_length_offset_cm`) whose 3D visual impact is hard to imagine in 2D:

- **No avatar needed**: Local cuff flare, collar strip ruffles, single-panel pleats, and free-hanging hem drape depend primarily on boundary arc-length mismatch and gravity/bending balance — not full-body contact.
- **Isometric arc-length conservation**: Fabric resists in-plane stretching much more strongly than out-of-plane bending. Therefore, when a 2D boundary arc of length $L_{2D}$ is attached to or hangs below a shorter base radius $R_0$, the excess perimeter $\Delta L = L_{2D} - 2\pi R_0$ buckles into $n$ radial waves of amplitude $A$ such that:

$$L_{3D}(A) = \int_{0}^{2\pi} \sqrt{\left(R(\theta)\right)^2 + \left(\frac{dR}{d\theta}\right)^2 + \left(\frac{dz}{d\theta}\right)^2}\,d\theta \approx L_{2D}$$

We solve for $A$ numerically via monotonic bisection in `< 0.2 ms` per candidate, ensuring the rendered 3D silhouette width and fold depth faithfully conserve 2D paper length rather than inventing arbitrary sine waves.

## 2. Four Supported Local Structures

### 2.1 Flare / Bell Sleeve (`flare_sleeve`)
- **Parameter**: Cuff spread ratio $r \in [1.2, 3.6]$ (recommended sweep `1.5, 1.8, 2.2, 2.6, 3.0`).
- **Inputs**: Upper arm circumference $C_{top}$ (default `30 cm`), sleeve length $H$ (default `32 cm`), spread ratio $r$.
- **Geometry**: Conical flare opening with effective hanging radius damped by fabric drape stiffness $k_{stiff}$, plus $n = \text{round}(4 + 3.2(r - 1))$ vertical wave flutes whose amplitude $A(v)$ grows smoothly along the sleeve axis $v \in [0, 1]$ as $v^{1.45}$.
- **Distortion Rejection ("烂的一定得干掉")**:
  - $r < 1.25$: `WARN_EXTREME` (flare too subtle to read as bell sleeve).
  - $r > 3.25$ or self-overlap crest ratio $> 0.88$: `REJECT_DISTORTED` (excessive radial buckling self-intersects without multi-layer contact solver).

### 2.2 Pleated / Ruffled Collar Strip (`pleated_collar`)
- **Parameter**: Strip gather/pleat ratio $r \in [1.2, 3.2]$ (default sweep `1.4, 1.8, 2.2, 2.6`).
- **Inputs**: Neckline ring circumference $C_{neck}$ (default `40 cm`), strip height $h$ (default `6.5 cm`), strip length $L_{strip} = r \cdot C_{neck}$.
- **Geometry**: Cylindrical/frustum collar ring whose top edge maintains length $L_{strip}$ via sinusoidal radial ripples solved by arc-length bisection.
- **Distortion Rejection**:
  - $r > 2.9$ on stiff/non-stretch fabric: `REJECT_DISTORTED` (fold walls collide at neckline attachment).

### 2.3 Local Pleat / Fold Intake (`local_pleat`)
- **Parameter**: Single-pleat intake depth $d \in [0.8, 4.5]\,\text{cm}$ (default sweep `1.5, 2.0, 2.5, 3.0 cm`).
- **Inputs**: Panel width $W$, pleat count $k$ (default `4`), intake $d$ cm (total folded-in excess per pleat = $2d$ cm for knife/box pleats).
- **Geometry**: Piecewise smooth Z-folded surface along the top stitch line relaxing gradually toward the free lower edge (flare relaxation controlled by fabric stiffness).
- **Distortion Rejection**:
  - Adjacent pleat overlap ($2d > 0.92 \cdot \text{pitch}$): `REJECT_DISTORTED` (adjacent pleats stack and collide).

### 2.4 Stretch-Tier Hem Drape (`hem_drape`)
- **Parameter**: 4 ERP/factory stretch tiers applied to identical 2D skirt panel length $L_0$ (default `78 cm`):
  - `non_stretch` (**4 无弹**): gravity elongation `+0.0%`, bend stiffness `0.85` (crisp A-line hold).
  - `low_stretch` (**3 微弹**): gravity elongation `+4.2%` (`+3.3 cm`), bend stiffness `0.62`.
  - `mid_stretch` (**2 中弹**): gravity elongation `+9.5%` (`+7.4 cm`), bend stiffness `0.40`.
  - `high_stretch` (**1 高弹**): gravity elongation `+16.8%` (`+13.1 cm`), bend stiffness `0.22` (heavy vertical drop, narrower side flare, noticeably longer silhouette).

## 3. Mandatory `5 mm` Physics Escalation Boundary

Pure local geometry **must fail closed** (`ESCALATE_5MM_PHYSICS`) whenever any of the following is true:
1. **Elastic Shirring / Smocking (`elastic_cuff` or `--has-elastic`)**: Elastic thread pulls cloth radially inward while creating dense irregular micro-buckles. As verified in live pattern review, neither pure geometric wave approximation nor coarse `15 mm` simulation reproduces real elastic gathering; full 3D physical cloth simulation at `Particle Distance <= 5 mm` with explicit elastic tension is required.
2. **Multi-layer shell + lining interaction** or **body-contact fit/pressure evaluation**: Route to full CLO 3D (`d2g-3d-shirring-gather` / `d2g-3d-multilayer-mesh-physics` / `red-zone-off`).
