# Surface pattern in the experimental frame — independent comparison

The machine-readable [comparison](pynite-comparison.json) records four synthetic frames
reconstructed in a separate **PyNiteFEA 3.2.2** environment. It independently accumulates each
one-way panel's two line reactions by geometry, then applies those loads to the reference frame;
it does not import the application's model or mapping. Both panel span directions and both
selected components are represented, with unequal floor pressures and edge/interior loads.

**14,328 scalar comparisons** passed: mapped beam/station loads, global applied resultant,
node displacements, support reactions, member end actions, section cuts and component extrema.
The largest recorded action difference was approximately **2.19 × 10⁻¹¹ kN or kN·m**;
the largest displacement difference was approximately **6.24 × 10⁻¹⁷ m or rad**. Three
rehashed negative controls (pattern, support and source pressure) were rejected. Each fixture,
comparison group, tolerance, input and tool hash is in the JSON. Its SHA-256 is
`f71a376194aa586c842352939a98e3afc76405fa230a198d0c7ea7d9f6096643`.

Both programs share idealised **linear elastic Euler–Bernoulli centreline** assumptions. This
is a finite synthetic software crosscheck, not a slab analysis, independent current-code check,
real-project validation, seismic acceptance or licensed-engineer approval. The reference
program and its dependencies are not bundled with the application.

The first Windows candidate `2210932` **failed**, before packaging, because the minimum-size
Analysis layout overflowed by 4 pixels in each theme. Its [failure record](windows-2210932-failed.json)
is retained. The corrected [`c79d6ba` Windows build](windows-c79d6ba.json) subsequently passed
those focused tests, 2,592 full tests and source/frozen comparisons. The separate
[Linux source gate](source-c79d6ba.json) also passed 2,592 tests and serial smokes, using an
offscreen Qt bridge rather than a real display.

## Reproduce

With pinned application dependencies and the real OpenSees wheel libraries available, run the
fixture generator to a **new** directory. In a separately installed PyNiteFEA 3.2.2 environment,
run the comparator to a **new** output file:

```text
python tools/generate_surface_frame_crosscheck.py --output <new-fixture-directory>
python tools/compare_surface_frame_pynite.py --input <fixture-directory> --output <new-comparison.json>
```

The fixture files were scratch outputs and are not committed; their hashes and explicit inputs
are recorded. Floating-point outputs may depend on platform and dependency versions, which the
comparison records. Acceptance still requires the application's actual source and frozen UI
and file tests, separate Windows testing, controlled code data and professional review.
