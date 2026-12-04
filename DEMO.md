# Demonstration

A sequence for showing the experiment live, in about seven minutes. The
results are those of the evaluators, not a claim of conformance.

[scripts/demo.sh](scripts/demo.sh) runs every step from a clean directory,
and the [demo workflow](.github/workflows/demo.yml) runs it on a clean
GitHub runner. Use a recent green run of that workflow as the fallback.
The script uses the kit and the plugin from this organization, the
plugin at v0.1.0-alpha.2, and the sample project selfcert-example. Each
is a variable:

```bash
EXAMPLE_REPO=TakashiNinjouji/selfcert-example \
KIT_REPO=self-assessment-automation/kit \
KIT_REF=main \
PVTR_MODULE=github.com/self-assessment-automation/pvtr-selfassess \
PVTR_REF=v0.1.0-alpha.2 \
scripts/demo.sh
```

Prepare once: Python 3, Git, Go 1.26 and an authenticated `gh` CLI.

## Talk topics and where they are shown

| Topic | Step | What to show | Recorded run or file |
| --- | --- | --- | --- |
| The kit | 4 | A new project starts at 0 `Passed`; one maintainer review makes one item `Passed` | [kit README](https://github.com/self-assessment-automation/kit#get-started) |
| The Policy (L3) as an input | 5 | The item's assessment plan: review method, maximum review age as a parameter, required evidence | `output/gemara-policy.json`; the signed copy in each record of selfcert-example's `evidence` branch |
| Review logs as L5 | 5 | The maintainer's entry with the SHA-256 of the reviewed file, referred to by the checklist entry | `output/gemara-reviews-<login>.json`; signed with the evaluation since `e17fb3a` |
| Privateer integration | 6 | The plugin reads only Gemara documents and two local supplements, and matches the kit on all 69 items in results and rules | [pvtr-selfassess](https://github.com/self-assessment-automation/pvtr-selfassess), its [selfcert](https://github.com/self-assessment-automation/pvtr-selfassess/actions/workflows/selfcert.yml) and [ci](https://github.com/self-assessment-automation/pvtr-selfassess/actions/workflows/ci.yml) runs |
| Signed, verifiable results | 2, 3 | Signatures and digests of eleven files; a changed record is detected | [selfcert-example CI](https://github.com/TakashiNinjouji/selfcert-example/actions/workflows/ci.yml?query=branch%3Amain), [VERIFY-EVIDENCE.md](https://github.com/TakashiNinjouji/selfcert-example/blob/main/docs/VERIFY-EVIDENCE.md) |
| Limits | 7, and below | Editing reviewed evidence voids the review; conformance is never declared by the tools; what Gemara cannot express yet | [GEMARA-SUPPLEMENTS.md](https://github.com/self-assessment-automation/kit/blob/main/GEMARA-SUPPLEMENTS.md) |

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
python3 scripts/verify_evidence.py --latest --kind supply
python3 "$LAB/scripts/show_summary.py"
```

`--kind supply` selects the latest evaluation of a push to main; records
of scheduled monitoring runs are checked the same way without it. The
evidence branch only adds records, the stored copies of eleven files
match the recorded digests, and GitHub artifact attestations sign them for
this repository, workflow, commit and run. The eleven files include the
Gemara Policy and the Evaluation Logs that both evaluators used or wrote.

[show_summary.py](scripts/show_summary.py) prints the sample's results from
that verified record: 67 of 69 items `Passed`. The two items left are the
completeness affirmations, OC-5230-33 and OC-18974-34, which the maintainer
makes with the declaration; the tools do not declare conformance.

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

A project starts with every item `Needs Review`, which means waiting for a
maintainer's review, not a failure. A maintainer review binds the answer to
the SHA-256 of the evidence it covers. With `MORE_REVIEWS=1`, the script
also records reviews of OC-5230-14 (the procedures file), OC-5230-30 and
OC-18974-01; step 7 then voids the three that cover POLICY.md and keeps
OC-5230-14.

## 5. The Policy (L3) and the review log (L5)

```bash
python3 kit/export/gemara.py policy
python3 kit/export/gemara.py reviews
python3 "$LAB/scripts/show_trace.py" OC-5230-01
```

[show_trace.py](scripts/show_trace.py), from a clone of this repository at
`$LAB` and run in the project directory, follows one item through the
documents: the checklist entry names its assessment plan in the Policy
and the rules that ran, and its evidence is the maintainer's entry in the
review log, which records the SHA-256 of the reviewed file:

```text
gemara-checklist-evaluation.json: OC-5230-01 Passed
  rules run: maintainer-answer, reviewer-authorized, review-fresh, evidence-reviewed, records-complete
  plan MY-PROJECT-POLICY / AP-OC-5230-01 (L3 Policy):
    method EV-REVIEW, parameters {"max-review-age-days": ["365"]}
    Maintainer review recording the SHA-256 of POLICY.md. A review older than 365 days does not count.
  evidence OC-5230-01-review (EvaluationLog) -> MY-PROJECT-REVIEWS-MY-LOGIN / OC-5230-01
    review log (L5): Passed, "Adopted POLICY.md version 1.0"
      reviewed POLICY.md sha256:…
```

## 6. Evaluate the same project with the Privateer plugin

```bash
go install github.com/self-assessment-automation/pvtr-selfassess/cmd/pvtr-selfassess@v0.1.0-alpha.2
pvtr-selfassess evaluate --root . --out output/pvtr-checklist-evaluation.json
python3 kit/evaluate/parity.py output/gemara-checklist-evaluation.json output/pvtr-checklist-evaluation.json
python3 "$LAB/scripts/show_trace.py" OC-5230-01 output/pvtr-checklist-evaluation.json
```

Expected: `69 of 69 items match … ; rules differ for 0 items; evidence
differs for 0 items`. The plugin reads only Gemara documents and the two
local supplements, and agrees with the kit in each result, in the rules
that decided it and in the evidence it names. Its trace reaches the same
plan and the same review log entry as the kit's. The evidence comparison
needs kit v0.1.0-alpha.2 or later.

## 7. Change the reviewed policy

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
The fallback recording below shows all seven steps.

## Recording

A recording of a real run serves as the fallback during the talk. With
`DEMO_PACE=typed`, the script runs the same commands as above, but types
each one before running it, gives each step a screen with its heading and
what it shows, and opens and closes with a card naming the repositories,
versions and date. Every command and every output is real; only the pace
changes. The demo workflow runs both paces.

Set the terminal to 100 columns by 28 rows, a large font and a dark
background. Use a neutral prompt, since the prompt is not recorded but the
window may be. Then, with Python 3, Git, Go 1.26, an authenticated `gh` and
[asciinema](https://asciinema.org):

```bash
export KIT_REF=v0.1.0-alpha.2
asciinema rec -c 'DEMO_PACE=typed scripts/demo.sh' demo.cast
python3 scripts/shorten_waits.py demo.cast demo-short.cast
python3 scripts/render_cast.py demo-short.cast demo.mp4 --cols 100 --rows 28 --from-first-clear
```

[shorten_waits.py](scripts/shorten_waits.py) shortens waits longer than
ten seconds, such as the signature check, to two seconds, as the opening
card says, and keeps the pauses for reading each step. Record without
`--idle-time-limit`, which would shorten those pauses too. [render_cast.py](scripts/render_cast.py)
renders the recording at 1920x1080 in a dark, high-contrast theme with
Pillow, ffmpeg and DejaVu Sans Mono. Before sharing the recording, check
its first line for environment values, and its output for local paths or
names. Pacing can be changed with `TYPE_DELAY`, `STEP_PAUSE` and
`AFTER_PAUSE` (seconds).
