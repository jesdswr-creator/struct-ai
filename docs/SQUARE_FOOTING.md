# Square footing — four input groups, calculated pad width and bottom steel

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

Open **Calculate** and select **Square footing · size pad & bottom steel**.
This pad tool was delivered in the historical eleven-tool **8219032** bundle. Current source
has twelve tools, including a separate continued-bar transfer check. No command prompt or AI
is needed. The earlier **13da13e** bundle does not contain the pad or guided forms.
[Download and exact identity](WINDOWS_DRAFT_BUNDLE.md).

## What you enter

Start blank with all applicable groups visible. Turn off **Show all inputs** for optional
**Back / Next** navigation across the four groups. Navigation changes no values, acknowledgement
or valid result. An invalid field is revealed in its group instead of being left hidden. Scroll
within a longer form.

| Group | Necessary external facts or physical choices |
|---|---|
| Scope & reference | Calculation reference; public-draft code basis; manual unverified-data acknowledgement and confirmation that the displayed limited scope applies |
| Column size & checked reactions | Both column sides; independently checked service and factored axial reaction envelopes; load calculation reference |
| Soil report | Allowable soil bearing capacity in kPa; its **gross/net** convention; depth to the footing base; uniform dry soil/backfill unit weight; applicable geotechnical report reference |
| Materials & site limits | Proposed pad thickness; available square width; concrete/deformed-steel grades; specified cover; bottom-bar diameter; nominal maximum aggregate size |

There are **21 blank editable fields**, including the references and manual confirmations.
There is no question for pad width, effective depth, moment, stress, punching perimeter,
required steel area, bar count or spacing: the engine calculates these.

The two reaction envelopes include supported column weight at the pad top but exclude the
pad/backfill weights calculated here. **No building solver supplies reactions yet.** Do not
invent a load factor or assume that the factored load is 1.5 times the service load. Soil
capacity must be **allowable**, not ultimate; the report must establish its applicable basis,
depth, pad size and settlement context. A reference/checkbox is not independent verification.
One dry unit weight must apply to both original overburden and backfill. Different/layered
weights need a separate foundation model; they are not silently averaged.

## Scope: stop if it does not apply

Only a **uniform square normal-weight RC pad**, directly supporting a **centred rectangular
column**, on a level, dry, unsurcharged site with full contact and concentric compression.
No column moments, horizontal forces, uplift, groundwater, pedestal or interacting footings.
Do not discard real actions to make a project fit. Edge/combined/strip/raft/pile/sloped/stepped
foundations and seismic foundation approval are outside this operation.

Entered thickness must be **300–1000 mm**. Thinner-slab enhancement and thick-section face
reinforcement are not implemented. The full interior punching perimeter must fit. Unsupported
scope and missing/current-amended code data refuse without a result; no assumed replacement
value is inserted.

## Run and review

1. Review the scope and every supplied value. To explore the tool, explicitly choose
   **Load SAMPLE… → SAMPLE · axial square pad** and read its assumptions; this is not project data.
   Loading does not run anything. In the UI, the unverified-data acknowledgement resets to No.
2. Click **Run calculation**. Cancel remains responsive and suppresses partial/late output.
3. Read the short summary above the result tabs, then **Quantities / Checks / Trace / JSON**.
   The engine uses actual pad/backfill weights (excluding the column footprint), service soil
   pressure, and a disclosed **50 mm software width grid**. It does not resize supplied
   thickness, cover, diameter, grade or site limits to obtain a pass.
4. Both crossing-layer depths are derived; the smaller is used conservatively for both
   directions and punching. `Pu/A` is the net ULS upward-pressure bound, **not factored SBC**.
   Checks include column-face flexure, one-way shear with actual provided steel and slab
   maximum, punching, slab minimum steel/spacing, ductility/fit and straight bottom-bar Ld.
5. Failed bar trials remain inspectable. The first passing bar-dependent trial is only a
   candidate; any failed overall check means **REVISE SECTION and no passing layout**.
   More bars cannot rescue failed site width, punching or development. A search needing over
   256 trials refuses without partial output; this is a software budget, not a code allowance.
6. Edit explicit inputs and rerun after a failure. Edits clear stale summary/results/hashes.
   **Save/Open** retains integrity-bound history, not a current approval. Reopened calculations
   must be rerun. **Outputs** exports new input/result JSON or the exact Markdown trace.

**The pad operation does not check column bearing/force transfer, dowels, settlement,
groundwater, crack widths, full durability/serviceability or construction/BBS drawings.**
A [separate straight continued-bar transfer tool](FOOTING_TRANSFER.md) checks a limited subset;
it does not establish a complete connection, dowel/splice design or settlement.
A passing status is **DRAFT_FOOTING_SUBCHECKS_PASS**, never a complete-foundation approval.

## What the independent SAMPLE establishes — and does not

The explicit NPTEL-derived SAMPLE produces a **2600 × 2600 × 610 mm** pad and **17 Ø16 bars
in each direction at 155.25 mm centres** within the implemented sub-scope. Trials 14–16 fail
at least one actual-steel subcheck. It reports **UNVERIFIED CODE CONSTANTS USED: 66**.

Its gross service pressure is 244.758875739645 kPa with 25 kN/m³ normal RC and the column
footprint excluded from backfill. These conventions differ from the teaching example's
24 kN/m³, full-area backfill, rounded ULS pressure and assumed reinforcement percentage.
The source also contains an inconsistent printed weight total. The engine is not tuned to
reproduce that total or the example's 18 bars. [Exact statics, material law and comparison](research/SQUARE_FOOTING_DRAFT_BASIS.md).

At the **8219032** pad checkpoint all 253 catalogue records were unverified (246 numeric and
seven missing). The transfer checkpoint had **257 unverified records: 250 numeric and seven
missing**; current source has 296 unverified records after later seismic-weight/factor,
spectrum and M5 load-combination additions. The original 16 pad records and previous 237
records remain unchanged.
Selected supplied scan pages have since been inspected, but full controlled-current-code
and amendment review remain incomplete. Current-amended-code requests
remain blocked. [Actual tests, failures, captures and native build](evidence/simple-footing/README.md).

## Optional assistant

Quoted numbers with exact units may be proposed for review. Every footing choice and boolean,
including gross/net basis, material choices and scope/code acknowledgements, is **manual-only**.
The assistant cannot infer soil capacity, reactions, geometry or load factors, run engineering,
select a better-looking result or approve the pad. Its guide retains all returned failures and
provenance. Automated assistant evidence uses a labelled HTTP fixture, not a live model.

![Actual soil-report group and scoped result](screenshots/simple-footing/light-1366x768-scale-1-soil.png)

[Failed site-width result](screenshots/simple-footing/dark-1366x768-scale-1-failed-pad.png) ·
[Missing soil input revealed at 125% logical scale](screenshots/simple-footing/light-1100x700-scale-1.25-missing-soil-input.png) ·
[Full capture record](screenshots/simple-footing/README.md).
