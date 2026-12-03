#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Run the demonstration in DEMO.md from a clean directory.
#
#   scripts/demo.sh                 # all steps
#   WORK=/tmp/demo scripts/demo.sh  # keep the working directory
#
# The repositories are variables. The defaults are the kit and the plugin
# in self-assessment-automation: the plugin at v0.1.0-alpha.2 and the kit
# at KIT_REF, a branch or tag.
set -euo pipefail

: "${EXAMPLE_REPO:=TakashiNinjouji/selfcert-example}"
: "${KIT_REPO:=self-assessment-automation/kit}"
: "${KIT_REF:=main}"
: "${PVTR_MODULE:=github.com/self-assessment-automation/pvtr-selfassess}"
: "${PVTR_REF:=v0.1.0-alpha.2}"
: "${WORK:=$(mktemp -d)}"
: "${SKIP_SIGNATURES:=}"   # set to 1 to check digests only, without gh
: "${SKIP_PLUGIN:=}"       # set to 1 where Go modules cannot be downloaded

HERE=$(cd "$(dirname "$0")" && pwd)

step() { printf '\n== %s\n' "$*"; }

step "1. Clone the sample project with the kit as a submodule"
git clone -q --recurse-submodules "https://github.com/$EXAMPLE_REPO" "$WORK/example"
cd "$WORK/example"
git fetch -q origin evidence:refs/remotes/origin/evidence
commit=$(git rev-parse --short=12 origin/main)
echo "main is at $commit"

step "2. Verify the latest signed evaluation of main"
python3 scripts/verify_evidence.py --latest ${SKIP_SIGNATURES:+--digests-only}

step "3. Detect a changed record"
git worktree add -q -b tampered "$WORK/ledger" origin/evidence
copy=$(git ls-tree -r --name-only origin/evidence records/supply | grep '/readiness.json$' | tail -1)
echo '{}' > "$WORK/ledger/$copy"
git -C "$WORK/ledger" -c user.name=demo -c user.email=demo@example.invalid commit -qam "change a record"
if python3 scripts/verify_evidence.py --latest --ref tampered --digests-only; then
  echo "ERROR: the changed record was not detected" >&2; exit 1
fi
echo "The change was detected, as expected."
git worktree remove --force "$WORK/ledger"
git branch -q -D tampered

step "4. Start a new project with the kit"
git clone -q --branch "$KIT_REF" "https://github.com/$KIT_REPO" "$WORK/kit"
mkdir "$WORK/my-project"
cd "$WORK/my-project"
python3 "$WORK/kit/init.py" --target . --project my-project --maintainer my-login
python3 "$WORK/kit/evaluate/selfcert.py" evaluate
python3 "$WORK/kit/review.py" record OC-5230-01 --answer yes --reviewer my-login \
  --rationale "Adopted POLICY.md version 1.0"
python3 "$WORK/kit/evaluate/selfcert.py" evaluate

step "5. The Policy (L3) and the review log (L5) as Gemara documents"
python3 "$WORK/kit/export/gemara.py" policy
python3 "$WORK/kit/export/gemara.py" reviews
python3 "$HERE/show_trace.py" OC-5230-01

if [ -z "$SKIP_PLUGIN" ]; then
  step "6. Evaluate the same project with the Privateer plugin"
  cmd=${PVTR_MODULE##*/}   # the command is named after its repository
  GOBIN="$WORK/bin" go install "$PVTR_MODULE/cmd/$cmd@$PVTR_REF"
  "$WORK/bin/$cmd" evaluate --root . --out output/pvtr-checklist-evaluation.json
  python3 "$WORK/kit/evaluate/parity.py" output/gemara-checklist-evaluation.json output/pvtr-checklist-evaluation.json
  python3 "$HERE/show_trace.py" OC-5230-01 output/pvtr-checklist-evaluation.json
fi

step "7. Change the reviewed policy"
echo "edit" >> POLICY.md
python3 "$WORK/kit/evaluate/selfcert.py" evaluate

step "Done"
echo "Working directory: $WORK"
