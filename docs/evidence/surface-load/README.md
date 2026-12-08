# One-way surface-load take-down — verification record

[Feature assumptions and user guide](../../SURFACE_LOAD_TAKEDOWN.md) ·
[Original scope and gates](../../SURFACE_LOAD_TAKEDOWN_PLAN.md)

## Source checkpoint `69724f7`

The [machine-readable source record](source-69724f7.json) describes the tested commit
and observed process outcomes. The full source gate exited **0**: **2,516 tests in 839.27 s**,
Ruff and formatting checks. Six research tests were run separately and are not part of that
count. Synthetic checks include both panel span directions, panel-by-panel support reactions,
1/2/3-bay edge and interior lines, different floor/roof pressures, zero/boundary values,
force and first-moment balances, corrupted/rehashed evidence, safe new-only files and native
UI edit/save/reopen.

The serial source smoke chain exited **0**, including the actual native surface/frame UI,
spawned OpenSees frame analysis, section commands, desktop, local assistant fixture and PDF
fixture. The surface fixture uses a 2-by-2 grid of 4 m by 5 m bays, 6/2 kN/m² dead/imposed
on the lower level and 4/1 on the roof. Its six Y beams have lower-level dead line loads
12/24/12/12/24/12 kN/m; lower-level forces are 480 and 160 kN. Its saved JSON SHA-256 is
`ca8f06a8cd11fc137ce9a8dc4fdf88ec92c14b338c665f3781f7dd08ba93fab6` and text SHA-256 is
`24e5022f58061a5ec490d3149a5e2aae18f24516d134783d76b7b248877645e1`.
The prior frame's eight synthetic JSON/text hashes match `89aad54`; this does not validate
other models or actual loads. Scratch logs and smoke outputs were not retained after the
workspace was reset; the recorded hashes identify the observed outputs, not committed files.

Linux Qt tests used a **scratch offscreen bridge with abort-on-use GL/EGL/DBus stubs**.
The pinned OpenSees wheel's actual library directory was supplied to the loader to resolve
its transitive BLAS dependency. An earlier focused process failed two frame tests before this
loader-path correction; it is not counted as passing. These source tests do not establish
real graphics, native Windows DPI or clean-machine acceptance. Neither the bridge nor the
local virtual environment is part of the Git commit or Windows distribution.

The current EQ26 replay retains 228 section results and two zero-moment refusals; its four
Table 27/12 A/B direct/conservative records are exactly equal to the
[earlier excerpt](../eq26/source-89aad54-excerpt.json) and remain **REVISE SECTION**. The
refusal message was clarified, so the full new replay file differs from the earlier one.
The approximately 30.5 m example is outside the proposed approximately 15 m scope. The
counterfactual chart study is not proof of the authors' method or an approval.

## Windows CI checkpoint `69724f7`

[Windows run 48042101333](https://github.com/jesdswr-creator/struct-ai/actions/runs/48042101333)
passed the full suite (**2,516 tests in 1,049.70 s**), Ruff/format, pinned dependency checks,
and all actual source/frozen smoke gates. Its targeted 63 surface tests overlap the full suite.
The packaged EXE's surface JSON and report matched the Windows source fixture byte-for-byte,
as did the eight prior frame fixture files. Section, desktop, assistant and synthetic PDF
comparisons also passed. [Windows evidence and artifact metadata](windows-69724f7.json).

[Download the unsigned Windows EXE + runtime](https://github.com/jesdswr-creator/struct-ai/actions/runs/48042101333/artifacts/16161816104).
Extract the entire ZIP, keep `_internal` beside `struct_ai.exe`, then open the EXE. GitHub
sign-in may be required. API: 65,961,520 bytes, ZIP SHA-256
`ea177e886085295680aa5f86f5e925877330d54604d1430afd617ee95574bfdb`, expires
**2026-12-15 11:07:18 UTC**. CI-reported EXE SHA-256:
`7b7880441ae3aaefffaf451568bc4bdac5b3d262a865acd6326ec2d9aa539de3`. Local download was
attempted, but the GitHub artifact redirect went to cloud storage unavailable in this sandbox;
neither ZIP nor EXE was independently rehashed here. The older `89aad54` binary lacks this
calculator.

This is an unsigned internal-use **draft**, not code compliance, complete building design,
independent clean-machine, physical-DPI, live-model or real-project acceptance. All code
records remain unverified and `design_building()` still refuses.
