# Road to 1.0

From 1.0, a source that is valid in 1.x stays valid, with the same meaning, in every later 1.y (spec section 14). So 1.0 is the point where the language becomes something we keep for good. Before then, any minor version may still change or remove syntax.

This page lists what has to be true before 1.0. Each item links to the issue or pull request that tracks it. A pull request that completes an item ticks it here.

## The language

- [x] **Decide the three open rendering RFCs.** Accept, change or decline them, in this order:
  - notes below their screen (#13);
  - arrows never cross frames (#16);
  - arrow labels on lanes (#17).

  All three were accepted, as RFCs 0001, 0002 and 0003, and implemented in #42, #43 and #44.
- [x] **Define when a spec version counts as released** (#19, RFC #20). Section 14 says a change that moves a pixel in a conformance output is a new minor version, but not when a version is released and stops changing. The RFC makes a version a draft until the maintainers tag it, so the open RFCs land in 0.1. Accepted as RFC 0004 and implemented in #45: a version is released by the tag `spec-v<MAJOR>.<MINOR>`.
- [x] **Decide what a note's `for=` means when it names its own screen** (#23, RFC #24). Today it's accepted silently and draws no marker on the frame, while a note without `for=` does. Either treat it like a note without `for=`, or report a diagnostic. Accepted as RFC 0005, which treats it like a note without `for=`, and implemented in #46.
- [x] **Review every component, flag and attribute for permanence** (#25). Rename or remove anything we wouldn't keep forever, while 0.x still allows it. Nothing was renamed or removed. The review led to RFC 0006 (`checked` and `on` on both controls, #47) and RFC 0007 (the `W206` warning, #48), and the eval it drew on led to RFC 0008 (a header inside a card or column, #37), whose implementation is #41.
- [ ] **Mark the specification final** for 1.0, not draft.

## Conformance

- [x] Every diagnostic code in section 15 has a conformance case.
- [x] Every component is rendered in at least one conformance case.
- [x] Every flag is rendered in at least one conformance case (#21).
- [ ] **Have the normalisation rules in conformance/NORMALISATION.md checked against a second renderer,** so that it is the spec being tested, not one implementation.

## Implementations

- [x] `@wirelith/core` passes every conformance case.
- [x] The Python validator passes every tree and diagnostics case.
- [x] **The Python validator reports the output-canvas size (`E701` after layout).** It builds as much of the overview as the size needs, and two conformance cases cover a canvas too wide and too tall.
- [ ] Wanted, not required: a renderer written independently of core that passes the whole suite.

## Checked by a person

These can't be checked by CI. They were listed as not verified when v0.1 was finished (#11).

- [x] The rendered examples look right to a person, at 1x and 2x. Every conformance case's reference output and the README picture were reviewed on 2026-11-14. The only problems found are already tracked: #13, #16, #17 and #24.
- [x] A PNG renders identically on macOS, Linux and Windows. Every case was rendered at 1x and 2x on each system on 2026-11-14, and all the files were byte-identical.
- [x] The MCP server works in a desktop MCP client: connect, read the prompt, validate, render. Checked on 2026-11-14, along with the spec resource and `convert`.
- [x] A model that has only seen the AI spec writes valid sources: the eval is run with at least two model families, and the scores are recorded (#26). The second family's errors are evidence for #25.
- [x] The font and icon attributions and license texts are complete. Packages didn't ship `NOTICE`; #27 fixed that, and the acceptance test now enforces it.
- [x] The hygiene checks really fail on a pull request with a non-noreply email, an unticked checkbox and a term the private denylist catches (#28, using a made-up test term). The local hooks, the post scanner and the merge block were checked too, and no log showed the term.
- [x] Nothing in the repository's history, pull requests or logs breaks the ground rules in CONTRIBUTING.md. Swept on 2026-11-14:
  - every commit, including the branches behind PRs, and every version of every file;
  - the sources embedded in PNGs;
  - every PR, issue, comment, review and edit history;
  - every CI log.

## Releases

- [x] **Decide when to publish the packages,** to npm and PyPI, during 0.x. The npm packages are published at 0.1.0 once spec 0.1 is released, and the Python package once it reports `E701` for the output canvas. [RELEASING.md](RELEASING.md) has the order.
- [x] **Write down how a release is cut:**
  - versions from changesets;
  - provenance for published packages;
  - tags for spec versions;
  - who may release.

  See [RELEASING.md](RELEASING.md). The packages are published by the Publish workflow, by hand, from protected release tags on `main`: `package-v*` for npm and `python-v*` for PyPI.
- [ ] **Release 1.0** of the spec, the conformance suite and the reference packages together.
