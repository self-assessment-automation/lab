#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Run the demonstration in DEMO.md from a clean directory.
#
#   scripts/demo.sh                     # all steps, as CI runs them
#   DEMO_PACE=typed scripts/demo.sh     # for a recording: types each command,
#                                       # then runs it, with a screen per step
#   WORK=/tmp/demo scripts/demo.sh      # keep the working directory
#
# Every command runs for real; the typed pace only changes how commands are
# shown and adds pauses. The repositories are variables. The defaults are
# the kit and the plugin in self-assessment-automation: the plugin at
# v0.1.0-alpha.2 and the kit at KIT_REF, a branch or tag.
set -euo pipefail

: "${EXAMPLE_REPO:=TakashiNinjouji/selfcert-example}"
: "${KIT_REPO:=self-assessment-automation/kit}"
: "${KIT_REF:=main}"
: "${PVTR_MODULE:=github.com/self-assessment-automation/pvtr-selfassess}"
: "${PVTR_REF:=v0.1.0-alpha.2}"
: "${WORK:=$(mktemp -d)}"
: "${SKIP_SIGNATURES:=}"   # set to 1 to check digests only, without gh
: "${SKIP_PLUGIN:=}"       # set to 1 where Go modules cannot be downloaded
: "${DEMO_PACE:=}"         # typed: pace for a recording
: "${TYPE_DELAY:=0.035}"   # seconds per typed character
: "${STEP_PAUSE:=3}"       # seconds to read a step's heading
: "${AFTER_PAUSE:=2}"      # seconds after each command's output
: "${MORE_REVIEWS:=}"      # set to 1 to record three more reviews in step 4

LAB=$(cd "$(dirname "$0")/.." && pwd)
export LAB
cmd=${PVTR_MODULE##*/}   # the plugin's command is named after its repository
mkdir -p "$WORK/bin"
export PATH="$WORK/bin:$PATH"
export GIT_PAGER=cat PAGER=cat   # never wait for a pager
STEPS=7
[ -n "$SKIP_PLUGIN" ] && STEPS=6
n=0

typed() { [ "$DEMO_PACE" = typed ]; }
pause() { if typed; then sleep "$1"; fi; }

# A heading for each step, with what the step shows.
step() {
  n=$((n + 1))
  title=$1
  if typed; then
    clear
    printf '\e[1;36mStep %d of %d  %s\e[0m\n\e[2m%s\e[0m\n\n' "$n" "$STEPS" "$1" "$2"
    pause "$STEP_PAUSE"
  else
    printf '\n== %d. %s\n' "$n" "$1"
  fi
}

# A new screen within a step, when its output would not fit on one.
part() {
  if typed; then
    clear
    printf '\e[1;36mStep %d of %d  %s\e[0m\n\e[2m%s\e[0m\n\n' "$n" "$STEPS" "$title" "$1"
    pause "$STEP_PAUSE"
  else
    printf -- '-- %s\n' "$1"
  fi
}

# Show a command, then run it. The command is shown as written, so
# $LAB stays a name; it is expanded only when the command runs.
show() {
  if typed; then
    printf '\e[1;32m$\e[0m '
    local i
    for ((i = 0; i < ${#1}; i++)); do
      printf '%s' "${1:i:1}"
      sleep "$TYPE_DELAY"
    done
    printf '\n'
    sleep 0.4
  else
    printf '+ %s\n' "$1"
  fi
}
run() { show "$1"; eval "$1"; pause "$AFTER_PAUSE"; }

if typed; then
  if [ "$(tput cols)" != 100 ] || [ "$(tput lines)" != 28 ]; then
    echo "Note: the terminal is $(tput cols)x$(tput lines); the recording is planned for 100x28." >&2
    sleep 2
  fi
  clear
  printf '\e[1mContinuous OpenChain self-assessment with Gemara\e[0m\n\n'
  printf 'A recorded run of scripts/demo.sh from self-assessment-automation/lab.\n'
  printf 'Every command runs for real. Waiting times may be shortened.\n\n'
  printf '  sample  %s\n  kit     %s at %s\n  plugin  %s at %s\n  date    %s\n\n' \
    "$EXAMPLE_REPO" "$KIT_REPO" "$KIT_REF" "${PVTR_MODULE#github.com/}" "$PVTR_REF" "$(date -u +%Y-%m-%d) (UTC)"
  printf '\e[2mThe results are those of the evaluators, not a claim of conformance.\e[0m\n'
  pause 6
fi

cd "$WORK"

step "Clone the sample project" \
  "The sample keeps the signed results of each evaluation of main on its evidence branch."
run "git clone -q --recurse-submodules https://github.com/$EXAMPLE_REPO example"
run "cd example"
run "git fetch -q origin evidence:refs/remotes/origin/evidence"
commit=$(git rev-parse --short=12 origin/main)
run "git log -1 --format='main is at %h: %s' origin/main"

step "Verify the latest signed evaluation of main" \
  $'The digests of the eleven stored files match, and the branch only adds records.\nThe signatures are checked with GitHub, which takes a while.'
run "python3 scripts/verify_evidence.py --latest --kind supply${SKIP_SIGNATURES:+ --digests-only}"
part "The sample's own results, read from the record whose signatures were just verified."
run "python3 \$LAB/scripts/show_summary.py"

step "Detect a changed record" \
  "One stored copy is changed on a local branch. The real evidence branch is not touched."
run "git worktree add -q -b tampered ../ledger origin/evidence"
copy=$(git ls-tree -r --name-only origin/evidence records/supply | grep '/readiness.json$' | tail -1)
run "echo '{}' > ../ledger/$copy"
run "git -C ../ledger -c user.name=demo -c user.email=demo@example.invalid \\
    commit -qam 'change a record'"
show "python3 scripts/verify_evidence.py --latest --ref tampered --digests-only"
if python3 scripts/verify_evidence.py --latest --ref tampered --digests-only; then
  echo "ERROR: the changed record was not detected" >&2; exit 1
fi
echo "The change was detected, as expected."
pause "$AFTER_PAUSE"
git worktree remove --force ../ledger
git branch -q -D tampered

step "Start a new project with the kit" \
  $'A new project starts at 0 Passed. One maintainer review makes one item Passed.\nNeeds Review means waiting for a maintainer\'s review, not a failure.'
cd "$WORK"
mkdir my-project
run "cd my-project"
run "git clone -q --branch $KIT_REF https://github.com/$KIT_REPO kit"
run "python3 kit/init.py --target . --project my-project --maintainer my-login"
run "python3 kit/evaluate/selfcert.py evaluate"
part "A maintainer review binds the answer to the SHA-256 of the file it covers."
run "python3 kit/review.py record OC-5230-01 --answer yes --reviewer my-login \\
    --rationale 'Adopted POLICY.md version 1.0'"
run "python3 kit/evaluate/selfcert.py evaluate"
if [ -n "$MORE_REVIEWS" ]; then
  part "Each further review moves one more item to Passed; the procedures file is reviewed too."
  run "for id in OC-5230-14 OC-5230-30 OC-18974-01; do
    python3 kit/review.py record \$id --answer yes --reviewer my-login \\
      --rationale 'Reviewed for the demonstration' > /dev/null
  done"
  run "python3 kit/evaluate/selfcert.py evaluate"
fi

step "The Policy (L3) and the review log (L5) as Gemara documents" \
  "The checklist entry names its plan in the Policy and the maintainer's review log entry."
run "python3 kit/export/gemara.py policy"
run "python3 kit/export/gemara.py reviews"
run "python3 \$LAB/scripts/show_trace.py OC-5230-01"

if [ -z "$SKIP_PLUGIN" ]; then
  step "Evaluate the same project with the Privateer plugin" \
    "Reading only Gemara documents, the plugin agrees on all 69 items: results, rules, evidence."
  run "GOBIN=\$PWD/../bin go install $PVTR_MODULE/cmd/$cmd@$PVTR_REF"
  part $'The plugin reads the Policy, the review log and the check logs; the kit compares the results.\nPrivateer prints its summary at ERROR level and counts Needs Review as Warnings.'
  run "$cmd evaluate --root . --out output/pvtr-checklist-evaluation.json"
  run "python3 kit/evaluate/parity.py output/gemara-checklist-evaluation.json \\
    output/pvtr-checklist-evaluation.json"
  part "The plugin's entry reaches the same plan and the same review log entry."
  run "python3 \$LAB/scripts/show_trace.py OC-5230-01 output/pvtr-checklist-evaluation.json"
fi

if [ -n "$MORE_REVIEWS" ]; then
  changed=$'Editing POLICY.md voids the three reviews that cover it, until they are reviewed again.\nThe review of the procedures file, OC-5230-14, still counts.'
else
  changed="Editing reviewed evidence returns the item to Needs Review until it is reviewed again."
fi
step "Change the reviewed policy" "$changed"
run "echo edit >> POLICY.md"
run "python3 kit/evaluate/selfcert.py evaluate"

if typed; then
  clear
  printf '\e[1mDone\e[0m\n\n'
  printf 'Recorded on %s (UTC) against %s main at %s.\n' "$(date -u +%Y-%m-%d)" "$EXAMPLE_REPO" "$commit"
  printf 'Steps: self-assessment-automation/lab DEMO.md\n'
  pause 5
else
  printf '\n== Done\nWorking directory: %s\n' "$WORK"
fi
