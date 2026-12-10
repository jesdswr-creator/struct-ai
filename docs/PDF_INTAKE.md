# PDF-first building intake — draft, not building design

The **Project** page can preview a column-layout PDF, collect human-entered notes, and
optionally show observations from a local Ollama vision model. It does **not** identify a
building model, establish dimensions or units, calculate loads, analyze the structure, design
members/foundations, or produce drawings. The **Generate building design** button is disabled.
All 286 current code records remain unverified. A licensed structural engineer must independently
establish and check the inputs and design. This is not permission to build.

The previously published Windows bundle from source `396cc5e` predates this PDF workflow.
A source change or a protocol fixture test does not establish that an older EXE contains it.

## Use it inside the desktop

1. Read the opening scope notice. On **Project → 1 Ollama**, either proceed without AI or
   open **Ollama connection**. Install and start Ollama separately. Click **Connect / refresh
   models**, then explicitly select an installed local vision-capable model; nothing is
   connected, downloaded, selected or sent on application startup. A text-only model will
   be refused for page review.
2. On **2 PDF**, use **Choose / reattach PDF…** to select an unencrypted PDF no larger than
   20,000,000 bytes and no more than 50 pages. The selected page is rendered locally in a
   separate, cancellable process. Choose a page and **Load page**; **Fit page** and **100%
   rendered pixels** control the preview. The text box shows the PDF's text layer, if any,
   with a visible truncation notice where applicable. Image-only scans have no extracted text:
   OCR is not provided. Rendering/downsampling/JPEG compression can make small labels unreadable;
   always inspect the original drawing, not only the preview.
3. Optional: for the currently displayed page and selected model, check **Send this page image
   and text excerpt to my local Ollama**, then click **Review page with local vision**. Only
   this explicit action sends the rendered JPEG and at most the first 4,000 characters of its
   text layer to the selected loopback server. The model's observations are **untrusted**;
   a text-layer substring match is only a literal match, not proof of the label, position,
   dimensions, scale, interpretation, or engineering correctness. Changing the page, model
   or endpoint clears consent and observations. Cancel suppresses late results and attempts a
   bounded model release; any failure to confirm release is an error. The local server and
   other clients are not controlled by this application.
4. On **3 Facts**, enter only information you independently know; leave unknowns blank.
   These are free-text notes, not validated engineering inputs, and the questions are not a
   complete engineering checklist. Vision output does **not** fill fields, acknowledge codes,
   run calculations, or control a tool. Verify everything with the actual drawings and project
   sources.
5. On **4 Review & save**, inspect the missing-facts and unimplemented-work list. **Save intake
   to new file…** creates a new `.intake.json`; it refuses to overwrite an existing file. Use a
   new name for subsequent saves. **Open intake draft…** restores the human text and the PDF's
   SHA-256/page count only. **Reattach** the exact original PDF to view it again; a mismatch is
   refused. **Replace PDF…** requires confirmation, clears previous observations, and retains
   the human notes for rechecking. New/open/close ask before discarding unsaved intake changes.
   The top-bar **New/Open/Save** buttons refer to a separate *section workspace*, not this intake.

## Local model choice and privacy

The connection panel also offers an optional **Download optional PDF vision candidate…** action for
`qwen3-vl:2b-instruct-q4_K_M`. Its confirmation defaults to **No** and describes the approximately
1.9 GB download, extra disk overhead, licence, network contact and Ollama 0.12.7+ requirement.
Ollama, not struct_ai, downloads from its registry; partial files may remain. The action does not
send a PDF or automatically select/run the model. The app checks server-advertised vision
capability, local GGUF/Q4 resource policy and the selected server-reported model digest before
review. These metadata are not independent attestation, memory-use guarantees, or accuracy
validation. The candidate has not been tested against a live model or actual project drawing
in this environment; compatibility and suitability remain open. No model weights are bundled.

Only direct literal-loopback HTTP is accepted (`127.0.0.1`, `::1`, or `localhost` normalized
without DNS); redirects, proxies and remote/cloud metadata are refused. Use a trusted local
Ollama installation: a server impersonating Ollama could forward or retain data, and Ollama/OS
logging, caching and other clients have their own policies. The app does not automatically
save the source PDF, its path, rendered page image, extracted text, or AI observations. The
saved draft does contain **your human-entered text**, which can itself be sensitive; it is plain
JSON, not encrypted. POSIX creation requests owner-only permissions; Windows access follows the
folder's inherited ACL. Protect and back up your files as appropriate. Clearing or closing is
not secure erasure from process/OS memory.

A SHA-256 binds a draft to the bytes reattached and detects accidental changes; it is not a
signature or proof that a drawing is authentic or correct. A person who can edit a draft can
also recompute its hash. Parsing is run in a separate process with a wall-clock deadline, and
file/page/render/output sizes are bounded, but this is **not a security sandbox or a guarantee
against memory exhaustion or malicious PDFs**. Use trusted documents and OS security controls.

## Evidence boundary and next gates

Synthetic vector, image-only and encrypted fixtures cover page rendering, text, size limits,
consent, rejection, save/reattach, cancellation and UI coordination. [Source/offscreen light and
dark UI captures](screenshots/pdf-intake/README.md) use only the fixed synthetic PDF. The
source/frozen smoke
uses a fixed synthetic PDF and a prescribed loopback HTTP protocol fixture; it is not live-model,
actual drawing, human acceptance, physical-DPI or engineering verification. Source and frozen
fixture checks passed on both Linux/offscreen and the Windows CI runner; see the
[recorded evidence](evidence/pdf-intake/README.md).

Whole-building input/model validation, load and seismic generation, 3D analysis, member and
foundation design, detailing, independent engineering verification and construction exports
remain unimplemented. Current-code provenance, live-model suitability, actual PDFs, target
hardware, clean no-Python Windows and physical-DPI acceptance, and professional review remain
open gates.
