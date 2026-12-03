# Working rules for the experiment

These rules apply to work on the experiment across its repositories:
[selfcert-kit](https://github.com/TakashiNinjouji/selfcert-kit),
[selfcert-pvtr](https://github.com/TakashiNinjouji/selfcert-pvtr),
[selfcert-example](https://github.com/TakashiNinjouji/selfcert-example)
and this repository. They were first written for selfcert-example and
moved here on 2026-12-03 with their history.

## Evidence and review

Never fabricate checklist evidence or affirm conformance on the
maintainer's behalf. Keep technical evaluation distinct from human review.
Never expose private vulnerability reports or credentials. Do not change a
file that a maintainer review cites by digest without a new review.

## Changes

Keep the Rust sample in selfcert-example minimal. Preserve Apache-2.0,
CC0-1.0 where it applies, and REUSE metadata. Update tests, documentation
and the evidence mapping when controls change. Follow the DCO requirements
of each repository and use only genuine contributor sign-offs. Use the
checked-in lock files and toolchain pins. Before reporting CI success,
verify the run and the commit in GitHub Actions. Preserve failure
diagnostics and enforce the existing technical, distribution and
declaration gates.

## Records in this repository

Read the [design](DESIGN.md) and the [implementation status](IMPLEMENTATION-STATUS.md)
before starting. For every substantive implementation change:

- Identify the affected milestones and acceptance criteria in [ALPHA-COMPLETION.md](ALPHA-COMPLETION.md).
- Update [IMPLEMENTATION-STATUS.md](IMPLEMENTATION-STATUS.md) with verified implementation and test results, citing the CI run.
- Update [ROADMAP.md](ROADMAP.md) when a milestone status changes.
- Update [FINDINGS.md](FINDINGS.md) when an experiment produces a meaningful observation, limitation or open question.
- Update a project's README only when its public overview requires revision.

Distinguish implementation status from verification status. A successful
CI run does not by itself establish conformance to a standard. Do not mark
a milestone as experimentally verified without supporting evidence. Treat
limitations and unsuccessful experiments as potentially valuable findings.
Keep the documentation technically neutral, concise and consistent with
the experimental purpose of the project.
