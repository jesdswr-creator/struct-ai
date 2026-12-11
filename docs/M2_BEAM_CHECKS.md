# Draft M2 beam component checks

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**
**Not a complete member or building design. No current-code compliance is established.**

Four explicitly requested operations now use the sole `engine_service` boundary:

| Operation | Implemented draft subchecks | Not claimed |
|---|---|---|
| `SHEAR_TORSION` | Table 19/20 shear; supplied vertical stirrups; rectangular closed-cage torsion, equivalent moments through M1; side-face requirements for a caller-declared frame beam with non-earthquake actions | Slabs/strips, shear-wall coupling beams and earthquake actions are refused; generated actions, support enhancement, curtailment, flanged torsion, seismic/system design and full bar/cage layout are not provided |
| `DEVELOPMENT_LENGTH` | Supplied straight length vs deformed-bar Ld, explicit stress/state/equal-diameter bundle | Lap, hook/bend credit, support M/V, joint/seismic anchorage or bundle-layout approval |
| `COVER_SPACING` | Base exposure cover/bar diameter, minimum horizontal/vertical clear spacing | Fire, maximum crack-spacing, concrete mix durability, cover reduction, cage-fit or construction tolerance |
| `DEFLECTION_LIMITS` | Both final and post-finish limits against documented externally supplied service deflections | Calculating building deflections, effective stiffness, creep/shrinkage/temperature or chart factors |

Requests for fire, maximum crack-spacing or span/depth charts raise `MissingCodeValue`.
Filling a single placeholder cannot enable an unimplemented workflow. All current-amended
code requests remain blocked. Do not interpret unrequested/unsupported checks as passed.

## Source use

```python
from struct_ai.services import engine_service
run = engine_service.assess_beam_checks(explicit_input_dict)
trace = engine_service.beam_checks_report(run)
```

Input and result models are strict, immutable and revalidated at service ingress. No
coercion, project/site defaults or automatic bar/section selection. Each `CheckResult`
is literal demand <= capacity, with no positive passing tolerance. Minimum provisions
are represented by required minimum as demand and actual provision as capacity.

```sh
python -m struct_ai.cli.beam_checks examples/SAMPLE_beam_shear.json \
  --output results/shear.json --report results/shear.md --error-output results/shear-error.json
```

The application entry also exposes `python -m struct_ai --beam-checks INPUT.json`,
and M1 via `--beam-flexure INPUT.json`. These switches are usable in the Windows EXE.
These M2 operations are now also available in native forms; ordinary desktop use needs no
command prompt. [Current desktop guide](DESKTOP_USER_GUIDE.md). No building design is implied.

All destination paths must be new and distinct. Error JSON is written only on error;
`REVISE_SECTION` is a completed failed assessment with result JSON, not an exception.
Exit **0** means only requested draft checks pass; **1** means revise; **2** means error.
No pass means verified code compliance. File-operation failures may leave partial outputs,
are reported nonzero and must not be treated as a completed result.

## Explicit SAMPLE inputs

- `examples/SAMPLE_beam_shear.json`
- `examples/SAMPLE_beam_torsion.json`
- `examples/SAMPLE_beam_development_length.json`
- `examples/SAMPLE_beam_cover_spacing.json`
- `examples/SAMPLE_beam_deflection_limits.json`

Samples are opt-in synthetic numerical inputs, **not a project design**. The deflection
sample contains supplied test numbers, not the result of any building analysis.

## Member/action scope and historical shear files

The ordinary beam `SHEAR_TORSION` operation now requires both manual declarations:
`member_role=FRAME_BEAM` and `action_scope=NON_SEISMIC_ONLY`. Slabs/solid-slab strips,
shear-wall coupling beams, actions including earthquake, and unknown/other classifications
are refused with no result. The caller must establish these facts: the program and local AI
**do not infer or verify them**, even from dimensions or a drawing. A non-earthquake case
may still belong to a seismic system requiring separately designed detailing; no IS 13920,
code-amendment, or overall system compliance follows from these subchecks. Other special
beam types or provisions remain the engineer's responsibility and this guard is not an
exhaustive applicability determination.

Older `beam-checks-draft-v1` shear results did not record either classification. Their
unchanged hashes and saved histories remain readable, with a prominent historical/unclassified
report warning. Opening an old workspace or importing an old input places both new choices
**blank**; no scope is guessed. Choose both explicitly and rerun. An old result cannot be
attached to newly filled choices, and direct calculation/CLI calls with old inputs are refused.
V2 shear results use `beam-shear-scope-draft-v2`; other M2 operations retain their v1 revision.
The historic report and results are not independent validation or authentication.

## Units, geometry and stress conventions

Actions are already-factored **kN / kN m**; geometry **mm**; areas **mm²**; stress **N/mm²**.
Shear/torsion magnitudes are used, while signed bending identifies the physical principal
layers. Pure torsion/zero bending is currently refused. Shear uses web width and active d;
torsion equivalent moment and side-face area use overall D. Closed stirrup centreline
width/depth are distinct from corner-bar centre distances; the latter depth is obtained
from the declared physical principal-layer centroids.

Shear formulas use the sourced **0.87fy** and explicitly report both declared and credited
stirrup fy (including the 415 N/mm² ceiling). M1 still uses **fy/1.15** for its constitutive
law; its data, numerical expectations and model revision are not changed. Equivalent
longitudinal moments and transverse torsion are conservatively retained for all nonzero
torsion, including below tau_c. No torsion is silently discarded.

The Table 19 axis and full selected grade column are consumed to validate monotonicity,
then linearly interpolated in actual tensile percentage; labelled end rows are explicit.
No interpolation between concrete grades, nor extrapolation above M40, is implemented.
Side-face reinforcement is additional, not credited to M1's two principal layers.

## Data and verification limits

M2 added **126 unverified records: 123 numeric and three null**. With M1 the catalogue had
**159 records: 155 numeric and four null at the M2 checkpoint**; the later M3 column
increment brought that checkpoint to **181** (177 numeric/four null). Further increments
brought the historical catalogue to **257 unverified records: 250 numeric and seven null**;
the [current catalogue](CODE_DATA_POLICY.md) has 296 unverified records, without changing
M2 values. Later seismic and M5 additions remain separate from the archived comparison.
Each result/report displays its
own actual-use count; this is not the inventory total. Data/inputs/results are hashed.

[Detailed adopted sources, known source discrepancies and restrictions](research/M2_DRAFT_DESIGN_BASIS.md).
Independent tests validate the implemented draft arithmetic and contracts, not the source's
current legal/engineering applicability. Controlled amendments, visual source review,
material applicability and independent licensed-engineer review remain outstanding.
