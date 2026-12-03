# struct_ai — Windows desktop draft

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**
**All code constants are UNVERIFIED. Not complete member or building design.**

## Open the app — no Python or command prompt

1. Extract the whole ZIP into a writable folder.
2. Keep **`_internal` beside `struct_ai.exe`**. The EXE is not a standalone one-file program.
3. Double-click **struct_ai.exe** and read the first-run notice.
4. Choose a tool on **Beams / Columns**, enter explicit data or opt into **Load SAMPLE…**,
   review all inputs and acknowledge the unverified data, then **Run calculation**.
5. Read **Quantities / Checks / Trace / JSON**. Failures remain **REVISE SECTION**; a passing
   component check does not approve a member or building. Use **Save/Open** and **Outputs**
   inside the app. Reopened results are historical until rerun.

Ten tools cover draft beam flexure, selected beam component checks, short symmetric rectangular
column P-M/biaxial assessment, and supplied ductile beam/column/joint subchecks. External actions,
nominal strengths, material tests and effective layout geometry are not independently verified.
Missing/ambiguous source data and unsupported scopes refuse; the app does not fill them in.
Full building modelling, loads/seismic analysis, envelopes, complete detailing, BBS and
construction exports are not implemented. The **Analysis** solver diagnostic is a benchmark,
not a building analysis. EQ26 reference discrepancies remain visible in **Outputs**.

Optional **Ollama** is installed separately. Open **Local assistant → Connection** to connect
or explicitly download/select a supported model. No runtime or weights are included, and no
AI service is needed for ordinary forms. AI cannot run engineering or choose/approve the
code basis, method, nominal capacities, effective geometry or manual confirmations.

## Identity, licensing and safety

- **`DRAFT-BUNDLE-MANIFEST.json`** identifies the exact source commit and hashes all payload files
  except the manifest itself. Later repository documentation does not upgrade an older EXE.
- The download is an unsigned, portable **internal-use test bundle**, not an installer or
  commercial release. GitHub retains it for seven days; sign-in may be required to download.
- Keep all [third-party notices](_internal/struct_ai/gui/resources/NOTICES.md),
  [native/Qt licences](_internal/struct_ai/gui/resources/licenses/) and
  [Inter licence](_internal/struct_ai/gui/resources/fonts/OFL.txt). OpenSeesPy commercial
  redistribution requires separate permission. Qt/PySide6 uses dynamically linked LGPL libraries.
- Do not disable antivirus or bypass organisational policy. Scan the files and obtain IT approval.
- Build-runner tests are not clean no-Python Windows, physical-DPI, live-model, 4 GB performance
  or licensed-engineer acceptance. Earlier user acceptance does not automatically cover this build.
- Logs: **`%APPDATA%\struct_ai\logs`**. Copyable errors include the relevant clause/value/limit.

Only this EXE/runtime bundle is an Actions artifact: no raw test evidence, repeated screenshots,
CMD launcher or model weights. Tests and actual source/frozen comparisons remain build gates;
logs are in the workflow run. Detailed guides, source decisions and historical evidence remain
in the [source repository](https://github.com/jesdswr-creator/struct-ai).
