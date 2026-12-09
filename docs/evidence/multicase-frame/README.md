# Multi-case mechanics — synthetic independent comparison

The machine-readable [comparison](pynite-comparison.json) records a two-storey, two-by-two
bay fixed-base frame with 42 members and 27 nodes. The sources are independently reconstructed
from explicit inputs: one-way dead/imposed panel loads plus manually prescribed X/Y joint
patterns with offsets. Four signed factor rows include two mixed orthogonal rows and a reversal.
In a separate **PyNiteFEA 3.2.2** environment the comparator applies each source as its own
load case and **solves each combination directly**, without importing Struct AI mechanics or
relying on the app's superposition. Panel reactions and joint patterns are reconstructed
independently by geometry.

**11,472 scalar comparisons passed**, including 5,040 simultaneous section-cut components,
3,024 concurrent actions accompanying component extrema, 504 scalar extrema (including
12 reported interior extrema), plus global applied resultants, displacements, support reactions
and member end actions. Maximum observed action difference was approximately
**5.68 × 10⁻¹¹ kN or kN·m**; displacement/rotation difference was **2.79 × 10⁻¹⁶ m or rad**.
The comparator rejected rehashed support, concurrent-cut and source-pressure negative controls.
Inputs, factor rows, tolerances, source hashes and exact group counts are recorded in the JSON.
Its SHA-256 is `a183a2e6db7abcd25857dcfb58c34e9b53814784113456a2e2d57ed023d792a2`.

Both programs share idealised linear-elastic Euler–Bernoulli assumptions. This finite
synthetic comparison is **not** verification of a real building, earthquake actions, a
code-complete combination set, physical joint faces, member design or professional approval.
The reference program is not bundled. The 13-row IITGN option is illustrative and incomplete.

The [Linux source checkpoint](source-ac1aaa3.json) records **2,637 passing tests**, Ruff and
format checks, actual source UI/file smoke and an isolated maximum-grid **12-source/64-row**
transport smoke. The latter returned an 8,445,823-byte worker result and an 18,597,673-byte
pretty-printed file for this particular synthetic input. The earlier harness attempt failed and
is not counted. Offscreen/scaled-Qt tests do not establish actual-display or physical-DPI
acceptance. The three new targeted Windows CI steps (workflow, 1.25 scale and bounds) passed;
when last checked, the [full Windows source/frozen run](https://github.com/jesdswr-creator/struct-ai/actions/runs/48240746162)
was still in progress. Check its final conclusion before claiming a new Windows build.

## Reproduce

Generate synthetic files into a **new** directory with the pinned application dependencies and
real OpenSees libraries. In a separately installed PyNiteFEA 3.2.2 environment, run:

```text
python tools/generate_multicase_crosscheck.py --output <new-fixture-directory>
python tools/compare_multicase_pynite.py <new-fixture-directory>/mixed.combinations.json <new-fixture-directory>/probes.json --evidence <new-comparison.json>
```

The large generated fixtures are scratch outputs, not committed; their hashes are recorded.
The open-source solver comparison and this recorded result do not replace an actual source and
frozen UI/file test, current controlled code data, or a licensed engineer's review. Windows
source/frozen validation must be rerun for this increment; the older `c79d6ba` bundle predates it.
