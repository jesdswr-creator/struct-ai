# Real pre-confinement history

Generated through the unchanged service before adding beam 7.6, at the 4101fa3 engineering
checkpoint (71ac258 changes only delivery/plan). `beam.section.json` is the actual version-2
workspace containing the original version-1 beam result; it is NOT recalculated by tests.
`identities.json` records exact inputs and actual result/data hashes for all three M4 samples.

Tests must preserve the beam file, historical input and result hashes verbatim, reopen with
new controls blank, and require explicit new input before a fresh beam calculation. Column
and joint runs must still reproduce their entire original hash. These are synthetic external
declarations, not certificates, independently verified capacities or a project drawing.
