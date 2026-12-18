# Calculate Bones with guide certificates and a reduced elastic response

18 December 2026 · AnthroForge 0.6.2 · Experimental results for right humerus Z scale, 0.7–1.5

**The 167.22 s fit used all three [earlier optimizations](shortcut-fit-precomputation.md)
and both guide certificates.** It kept the full elastic solve at every pose.

The equation simplification is **reduced-order modeling (ROM)**. In a separate test,
proper orthogonal decomposition (POD) captured the main patterns of anatomical motion.
QR-based discrete empirical interpolation (Q-DEIM) selected three coordinates to
measure. Linear superposition turned those measurements into an approximate skin
surface. We have no end-to-end timing for all six techniques together.

The [guide transport experiment](shortcut-guide-transport.md) keeps the five
measured optimizations and reduces work inside the guide update. It also tests
how well low-rank modes reconstruct corrected guides on the held-out poses.

## Which work can be combined?

| Stage | What the 167.22 s run did | Interaction with reduction |
| --- | --- | --- |
| Sample acquisition | Reused a freshly evaluated Final Skin when its inputs and revision matched. | A reduced preview cannot substitute for a directly evaluated sample. |
| Guide prediction | Reused compact reference neighborhoods and unchanged local contributions. | Keep this path. The reduced fields predict only the skin. |
| Guide contact | Used the two certificates below on actual guide and obstacle motion. | Every corrected guide segment still needs its own proof. |
| Elastic transfer | Solved the full linear system ten times. | POD with Q-DEIM can provide a provisional surface here. |
| Final Skin contact | Rejected provably separated triangle pairs before the detailed contact tests. | Apply the filter to the actual candidate. Recheck after any change of surface. |

The first, second and last rows are the original three optimizations. The Final Skin
triangle filter and the two guide checks operate on different meshes. For the
[accepted fitting workflow](../skin_workflow.md#fit-a-shortcut-to-bones), retain direct
targets, topology checks, diagnostics, replay and audits. A reduced preview can coexist
with this workflow, but the validated result must still come from the direct path.

## Measured command times

| Configuration | Guide correction (s) | Calculate Bones (s) |
| --- | ---: | ---: |
| Earlier shipped measurement | — | 758.22 |
| Matched control with the original three optimizations | 135.62 | 237.64 |
| Control plus local recheck | 87.62 | 188.50 |
| Both guide certificates and reserved feature storage | 66.45 | 167.22 |

Each row is one complete fit. The new control repeats the earlier 232.86 s compact
experiment. Compare the new runs to each other. The local recheck saved 49.13 s.
Early spatial exclusion and storage reservation together saved a further 21.29 s.
The combined saving was **70.42 s (29.6%)** against the matched control and
**591.00 s (77.9%)** against the earlier shipped command. Differences use unrounded
timings. Opening, building the reference skin, saving and the independent verification
replay are separate. Some development work overlapped the control and local recheck
runs, so small timing differences should be treated cautiously.

The combined log recorded **0.087384 s across ten full elastic calls**, about 0.052%
of the fit. Even free elastic solves would save less than 0.09 s here if everything
else stayed fixed. Guide transport took 158.74 s, including the 66.45 s of correction.
These nested times explain why accelerating only the equations has little effect on
a complete fit. There is no measured additional saving from using POD in this run.

## Two conservative guide certificates

The [existing search](../../native/attachment_math/kinetic_bounds.cpp) already checks
swept boxes and common separating axes. The prototype avoids repeating searches.
The idea of [subspace self-collision culling](https://viterbi-web.usc.edu/~jbarbic/selfCD/)
motivated the experiment. Each certificate proves that a specific check would give
the same decision as the existing search. It expires at the end of the step. No
collision decision carries over to another pose. A small error on the visible
skin cannot bound a corrected guide trajectory.

### 1. Local recheck after convergence

Let $y$ be the requested endpoint, $y'$ the converged endpoint, $a_i$ the prior
per-coordinate correction allowance and $a_0=0.5$ mm the initial allowance. Mark

$$
D=\{i:y'_i\ne y_i\ \lor\ a_i\ne a_0\}.
$$

Within this recheck, the start, prescribed obstacles and connectivity are fixed.
For pairs touching no marked vertex, the search inputs are identical. An absent
pair stays absent. A retained pair already passed the final zero-response iteration.
Requery all features touching $D$ against the scene, including potential new pairs.
Use the original kernel on scratch positions. Only a stable result certifies the step.

If any correction escapes its allowance, follow the original
[retry logic](../../native/attachment_math/kinetic_replay.cpp). If the local check
cannot fit the pair budget or finds a response, use the ordinary full recheck.
Keep cancellation, pass limits, verification and publication checks. Across 161
successful rechecks, the prototype reused 39,315,770 pair decisions and retested
637,506, a reuse fraction of 98.4%.

### 2. Spatial exclusion before index construction

Let $B_f$ enclose every corner of feature $f$ at both endpoints. Let $R$ enclose
the swept boxes of all moving features, including stationary corners of moving
edges and triangles. For a local recheck use all features touching $D$ instead.

$$
B_f\cap R=\varnothing\quad\Longrightarrow\quad B_f\cap B_g=\varnothing
\quad\text{for every queried feature }g.
$$

The existing search requires swept-box overlap. Exclude disjoint features before
building detailed bounds and the index. Keep touching or ambiguous boxes, the
original ordering of retained features, endpoint tests and correction allowances.
Full searches built detailed bounds for 82,314,167 of 231,234,364 feature visits,
excluding 64.4%. Storage reservation also changed in this run, so its contribution
cannot be separated from the early filter by these timings.

## Reduced-order modeling with POD and Q-DEIM

This character has six enclosure checkpoints and no active tissue edits. Let $x^*$
denote the reference skin and $s$ the slider value. Write $p(s)$ for the 49,026 XYZ
displacement components of 16,342 retained anatomical supports, in meters relative
to the reference. The fixed [linear elastic operator](../../native/migration/deformation/elastic.hpp)
$L$ and symmetry projection $S$ give $x_{\rm sym}(s)=Sx^*+SLp(s)$ before any further
contact correction. On the 13 measured poses symmetry alone recovered the direct
result from the recorded proposal. Other motions may need contact correction.
A changed tissue-edit term must also be accounted for.

1. Stack support displacements at 0.7, 0.9, 1.1, 1.3 and 1.5 as columns. POD takes the
   leading $r$ left singular vectors $U_r$. No solved skin enters the basis selection.
2. Use [Q-DEIM](https://arxiv.org/abs/1505.00370) to select $r$ coordinates by
   column-pivoted QR on $U_r^\top$. Let $P^\top$ extract those coordinates.
3. Precompute one elastic response per basis direction. At runtime read the selected
   coordinate displacements $c(s)$ and blend the resulting fields $F$ by superposition.

$$
B=U_r(P^\top U_r)^{-1},\qquad F=SLB,\qquad c(s)=P^\top p(s).
$$

$$
\widehat{x}_{\rm sym}(s)=Sx^*+Fc(s),\qquad
x_{\rm sym}(s)-\widehat{x}_{\rm sym}(s)=SL(I-BP^\top)p(s).
$$

The formula is exact for displacements in the selected span. Its coefficients can
vary nonlinearly with the slider. That is why the earlier lower bound for one
affine function of scale does not apply. Rank three selected world X of right humerus
vertex 245 and world X and Z of vertex 89 on the right middle finger's distal phalanx.
These zero-based IDs belong to this capture. Recompute the basis and selection for
changed anatomy, support identities or control domain. Rebuild the fields if the
reference, proxy, solver settings or symmetry changes.

| Rank-three surface versus direct Final Skin | RMS (mm) | Maximum (mm) |
| --- | ---: | ---: |
| Original held-out scales 0.8, 1.0, 1.2, 1.4 | 0.00002433 | 0.00019332 |
| Additional scales 0.75, 0.95, 1.25, 1.45 | 0.00002259 | 0.00017731 |

The three double-precision fields occupied 633,456 bytes. Blending took a median
19.7 µs per evaluation over ten batches of 200 with the three coordinates available.
The probe evaluated the full anatomy to obtain them. This timing excludes preparation,
input acquisition, guide checks, contact, support predictions and diagnostics.
The probe also refitted four bones from the reconstructed targets. Over 81 slider
values the largest difference between the two rigs was 0.000059 mm. Those comparisons
measure rig agreement. Only the 13 listed poses have direct reference surfaces.

## Evidence and scope

The archived research probes are `AnthroForge-Certificates.zip` and
`AnthroForge-Reduction.zip`. The first includes the local recheck in `final.hpp`
and the timed harness in `runfinal.py`. The second includes `blend.py` for
replaying the three-field reconstruction on the captured coordinates. A full
fit also requires the original project and retained reference.

See the [timings, solver calls and numerical checks](evidence/shortcut-fit-methods.json).
The measurement used Windows, Ryzen 9 7900X3D, 32 GB RAM and an RTX 4080. Each fit
used 8,798 vertices, 8,796 quads, four bones, the same nine ordered samples and a
fresh return to 0.7. The probe compared the original and experimental CUDA paths.

- All nine direct meshes matched byte for byte. All 220 guide step coordinate hashes,
  peak pair counts and retries matched the control. The original kernel independently
  reproduced all 40 rounding decisions, including 14 rejections.
- All ten Final Skin contact calls matched in geometry and eight statistics. Held-out
  rig RMS was 0.368298 mm and the largest error was 2.627263 mm. Across 81 preview
  values the maximum difference from shipped playback was about $3.1\times10^{-9}$ mm.
  Both endpoints retained connectivity after reopening.
- The guide test suite passed 51 checks. All 600 synthetic comparisons matched,
  including 274 rejected motions and 148 cases with retries.

This is one project with one timed run per configuration. The reference still has
58 self-intersection warnings and incomplete Final Skin contact coverage. The probes
are experimental. Resolve the C++ runtime linker warning and test more projects,
memory pressure, cancellation and failure paths before integration.
