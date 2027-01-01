#!/usr/bin/env bash
# Local-only bootstrap; this script cannot be invoked by a remote queue job.
set -euo pipefail
umask 077
[[ $# == 1 && $1 =~ ^[a-f0-9]{40}$ ]] || { echo "Expected reviewed commit SHA" >&2; exit 2; }
commit=$1
repo="$HOME/Projects/spirenet"
state="$HOME/.local/state/spire-dispatch"
bin="$HOME/.local/bin"
units="$HOME/.config/systemd/user"
[[ $EUID != 0 ]] || { echo "Run as your normal user, never sudo" >&2; exit 2; }
git -C "$repo" cat-file -e "$commit^{commit}"
command -v gh >/dev/null
command -v python >/dev/null
command -v flock >/dev/null
systemctl --user show-environment >/dev/null
mkdir -p "$state" "$bin" "$units"
[[ ! -L $state && $(stat -c %a "$state") == 700 && -O $state ]] || { echo "Private state directory required" >&2; exit 2; }
# Do not terminate anything: the old status-only worker must be stopped explicitly.
# Never remove the durable job database.
exec 9>"$state/worker.lock"
flock -n 9 || { echo "Existing dispatcher active; stop only that verified status-only worker first" >&2; exit 3; }
if systemctl --user is-enabled --quiet spire-dispatch.service || systemctl --user is-active --quiet spire-dispatch.service; then
    echo "Disable the verified old status-only user service first" >&2
    exit 3
fi
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
mkdir -p "$temp/py/scripts" "$temp/py/tests"
git -C "$repo" show "$commit:py/scripts/remote_dispatch.py" > "$temp/py/scripts/remote_dispatch.py"
git -C "$repo" show "$commit:py/tests/test_remote_dispatch.py" > "$temp/py/tests/test_remote_dispatch.py"
git -C "$repo" show "$commit:py/configs/services/spire-dispatch-v2.service" > "$temp/spire-dispatch-v2.service"
python -B "$temp/py/tests/test_remote_dispatch.py"
systemd-analyze --user verify "$temp/spire-dispatch-v2.service"
for target in "$bin/spire-dispatch-v2.py" "$units/spire-dispatch-v2.service"; do
    [[ ! -e $target && ! -L $target ]] || { echo "V2 target exists; inspect rather than overwrite: $target" >&2; exit 4; }
done
install -m 0700 "$temp/py/scripts/remote_dispatch.py" "$bin/spire-dispatch-v2.py"
install -m 0600 "$temp/spire-dispatch-v2.service" "$units/spire-dispatch-v2.service"
systemctl --user daemon-reload
flock -u 9
systemctl --user enable --now spire-dispatch-v2.service
systemctl --user is-enabled spire-dispatch-v2.service
systemctl --user is-active spire-dispatch-v2.service
echo "Installed v2 project dispatcher. GPU launch remains disabled. Verify fresh capabilities/status round trip."
