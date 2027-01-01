#!/usr/bin/env bash
# Explicitly authorized local upgrade. Never invoked by a remote job.
set -euo pipefail
umask 077
[[ $# == 3 && $1 =~ ^[a-f0-9]{40}$ && $2 == --authorize-bounded-gpu && $3 == --publish-aggregate ]] || { echo "Usage: installer REVIEWED_SHA --authorize-bounded-gpu --publish-aggregate" >&2; exit 2; }
commit=$1
repo="$HOME/Projects/spirenet"
lib="$HOME/.local/lib/spire-dispatch-v3"
unit="$HOME/.config/systemd/user/spire-dispatch-v3.service"
state="$HOME/.local/state/spire-dispatch"
export PATH="$HOME/.local/bin:$HOME/.dotnet:/usr/local/bin:/usr/bin:/bin"
[[ $EUID != 0 ]] || { echo "Do not use sudo" >&2; exit 2; }
git -C "$repo" cat-file -e "$commit^{commit}"
[[ ! -e $lib && ! -L $lib && ! -e $unit && ! -L $unit && ! -e "$state/training-v3" ]] || {
    echo "Previous v3 files/profile exist; inspect locally, never overwrite or delete automatically" >&2
    exit 3
}
systemctl --user is-active --quiet spire-dispatch-v2.service
old=$(systemctl --user show -p ExecStart --value spire-dispatch-v2.service)
[[ $old == *"$HOME/.local/bin/spire-dispatch-v2.py --pr 2 --allow-project --allow-deploy"* && $old != *"--allow-resume"* ]] || {
    echo "Expected verified project-only v2 service" >&2; exit 3;
}
temp=$(mktemp -d)
stopped=0
finished=0
cleanup() {
    if [[ $stopped == 1 && $finished == 0 ]]; then
        systemctl --user disable --now spire-dispatch-v3.service >/dev/null 2>&1 || true
        systemctl --user enable --now spire-dispatch-v2.service || true
        echo "Upgrade did not complete; restored V2 where possible; preserve partial V3 profile and inspect local error." >&2
    fi
    rm -rf "$temp"
}
trap cleanup EXIT
mkdir -p "$temp/py/scripts" "$temp/py/tests"
for f in remote_dispatch.py remote_dispatch_v3.py remote_training_check.py; do
    git -C "$repo" show "$commit:py/scripts/$f" > "$temp/py/scripts/$f"
done
for f in test_remote_dispatch.py test_remote_dispatch_v3.py; do
    git -C "$repo" show "$commit:py/tests/$f" > "$temp/py/tests/$f"
    python -B "$temp/py/tests/$f"
done
git -C "$repo" show "$commit:py/configs/services/spire-dispatch-v3.service" > "$temp/spire-dispatch-v3.service"
systemd-analyze --user verify "$temp/spire-dispatch-v3.service"
PYTHONPATH="$temp/py/scripts" python -B -c 'import remote_dispatch as d; assert not d.process_active(), "Trainer/host active"'
systemctl --user stop spire-dispatch-v2.service
stopped=1
mkdir -p "$(dirname "$lib")" "$(dirname "$unit")"
mkdir -m 0700 "$lib"
for f in remote_dispatch.py remote_dispatch_v3.py remote_training_check.py; do
    install -m 0700 "$temp/py/scripts/$f" "$lib/$f"
done
# The explicit installer flags and unit grant bounded GPU permission.
# The manager must still run a successful fixed-profile enrollment and preflight before launching.
install -m 0600 "$temp/spire-dispatch-v3.service" "$unit"
systemctl --user daemon-reload
systemctl --user disable spire-dispatch-v2.service
systemctl --user enable --now spire-dispatch-v3.service
systemctl --user is-active spire-dispatch-v3.service
systemctl --user is-enabled spire-dispatch-v3.service
finished=1
echo "V3 online. No training launched. Remote profile enrollment and two successful short pilots required before longer runs."
