# Demonstration

A sequence for showing the experiment live, in about seven minutes. The
results are those of the evaluators, not a claim of conformance.

[scripts/demo.sh](scripts/demo.sh) runs every step from a clean directory,
and the [demo workflow](.github/workflows/demo.yml) runs it on a clean
GitHub runner. Use a recent green run of that workflow as the fallback.
The script uses the kit and the plugin from this organization at
v0.1.0-alpha.1 and the sample project selfcert-example. Each is a
variable:

```bash
EXAMPLE_REPO=TakashiNinjouji/selfcert-example \
KIT_REPO=self-assessment-automation/kit \
PVTR_MODULE=github.com/self-assessment-automation/pvtr-selfassess \
PVTR_REF=v0.1.0-alpha.1 \
scripts/demo.sh
```

Prepare once: Python 3, Git, Go 1.26 and an authenticated `gh` CLI.

## 0. How it fits together

Show the [diagram](README.md#how-the-repositories-fit-together): the kit
turns the OpenChain checklists into Gemara catalogs, evaluates a project's
records and writes Gemara documents; the Privateer plugin evaluates the
same project from those documents alone; the sample project keeps the
signed results of both.

## 1. The sample project

The script clones selfcert-example with the kit as a submodule. Its latest
[CI run on `main`](https://github.com/TakashiNinjouji/selfcert-example/actions/workflows/ci.yml?query=branch%3Amain)
reports 67 of 69 items `Passed`. The two completeness affirmations stay
`Needs Review`, because declaring conformance is left to the maintainer,
and the decision stays `NOT_DECLARED`.

## 2. Verify the latest signed evaluation

```bash
python3 scripts/verify_evidence.py --latest
```

The evidence branch only adds records, the stored copies of eleven files
match the recorded digests, and GitHub artifact attestations sign them for
this repository, workflow, commit and run. The eleven files include the
Gemara Policy and the Evaluation Logs that both evaluators used or wrote.

## 3. Detect a changed record

The script changes one stored copy on a local branch and verifies against
it. Expected: `Evidence branch is not append-only: commit … modified …`.
The real branch is not touched.

## 4. Start a new project with the kit

```bash
python3 kit/init.py --target . --project my-project --maintainer my-login
python3 kit/evaluate/selfcert.py evaluate        # 0 Passed, 69 Needs Review
python3 kit/review.py record OC-5230-01 --answer yes --reviewer my-login \
    --rationale "Adopted POLICY.md version 1.0"
python3 kit/evaluate/selfcert.py evaluate        # 1 Passed
```

A project starts with every item `Needs Review`. A maintainer review binds
the answer to the SHA-256 of the evidence it covers.

## 5. Evaluate the same project with the Privateer plugin

```bash
python3 kit/export/gemara.py policy
python3 kit/export/gemara.py reviews
go install github.com/self-assessment-automation/pvtr-selfassess/cmd/pvtr-selfassess@v0.1.0-alpha.1
pvtr-selfassess evaluate --root . --out output/pvtr-checklist-evaluation.json
python3 kit/evaluate/parity.py output/gemara-checklist-evaluation.json output/pvtr-checklist-evaluation.json
```

Expected: `69 of 69 items match … ; rules differ for 0 items`. The plugin
reads only Gemara documents and the two local supplements, and agrees with
the kit in each result and in the rules that decided it.

## 6. Change the reviewed policy

```bash
echo "edit" >> POLICY.md
python3 kit/evaluate/selfcert.py evaluate        # back to 0 Passed
```

Editing reviewed evidence returns the item to `Needs Review` until the
maintainer reviews it again.

## Also worth showing

- pvtr-selfassess evaluates its own repository with the kit: 0 `Passed`,
  69 `Needs Review`, the state in which any project starts.
  [selfcert workflow](https://github.com/self-assessment-automation/pvtr-selfassess/actions/workflows/selfcert.yml)
- The plugin also runs from the Privateer CLI, `pvtr run`.
  [pvtr job](https://github.com/self-assessment-automation/pvtr-selfassess/actions/workflows/ci.yml)
- What Gemara cannot express, and when each local supplement can go:
  [GEMARA-SUPPLEMENTS.md](https://github.com/self-assessment-automation/kit/blob/main/GEMARA-SUPPLEMENTS.md)

## Fallback

Without network or `gh`, show the latest green run of the demo workflow
and run the script with `SKIP_SIGNATURES=1 SKIP_PLUGIN=1`, which checks the
digests only and skips the plugin.
