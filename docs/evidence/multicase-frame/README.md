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
acceptance. The [Windows source/frozen run](windows-ac1aaa3.json) on `ac1aaa3` completed
successfully with **2,637 tests**, the targeted workflow/1.25-scale/bounds gates and actual
frozen/source comparisons. That historical build does **not** contain the later multi-case
Translations tab or the extended real-dialog column-copy smoke.

The later [Linux `2a90b63` source checkpoint](source-2a90b63.json) records **2,650 tests**,
Ruff/format and actual offscreen source UI/file smoke, including both real default-cancel and
confirmed column-review choices. The maximum-size **12-source/64-row, 160-member** example
rendered and exported **4,096** concurrent column-translation pairs. Hand-built displacement
fixtures and an independently assembled 3D stiffness model checked the new extraction. An
initial background bound attempt exited 1 during native MPI shutdown and is not a pass; a serial
worker/UI repeat exited 0. The offscreen environment used non-distributable scratch graphics
dependencies. These results are synthetic and do not establish code drift compliance.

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
source/frozen validation for `2a90b63` subsequently passed on the
[Windows runner](windows-2a90b63.json); the `ac1aaa3` artifact covers only the earlier
arithmetic/multi-case increment. Both predate the later draft weight/factor tools and 80-row bound.

## Later draft weight/factor source run

The [later Linux source checkpoint](source-weight-template.json) passed **2,698 tests** and lint/format, plus a native offscreen
UI/modal/file smoke for a 15,600 kN arithmetic fixture and separate 73-row template. An
independent hand/sign oracle tests every generated factor vector. The maximum synthetic
12-source/80-row, 160-member example exited 0 with a **9,490,286-byte** worker message,
**20,550,297-byte** pretty file, and **5,120** translation records; UI reopen/rerun/export took
27.582 s on this environment. These are one synthetic input, not a universal runtime or
engineering claim. Source UI testing used abort-on-use scratch GL/EGL stubs and scratch DBus/
xkbcommon; none is a deployable library. The subsequent [Windows source/frozen gate](windows-a60fc19.json)
passed 2,698 tests and compared the new weight/template files; it is not clean-machine or
professional acceptance. A first full-suite run failed five
historical-inventory assertions; those were corrected to reconstruct old catalogues without
changing historical evidence, and a full rerun passed. The initial pre-created output directory
and two uninstalled-source smoke attempts also failed and are not counted.

The `a60fc19` Windows runner also passed a synthetic maximum 12-source/80-row UI/worker
smoke: **9,490,245** message bytes and **20,550,256** pretty-file bytes, with **5,120**
translation records. The available unsigned artifact and API-observed checksums are listed
in its [checkpoint](windows-a60fc19.json); its bytes were not independently downloaded/rehashed.
