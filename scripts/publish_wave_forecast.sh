#!/bin/bash
# Publish the newest three-day wave forecast from the server that makes it, with no site release:
#
#   publish_wave_forecast.sh <live folder> <work folder>
#
# A cron job runs this after each issue. sync_wave_forecast.py --pack cuts the newest issue down to one small file and
# checks it; the file is then committed to github.com/sigaihealth/ocean-wave-forecast, where the page reads it (through
# https://ocean.sig.ai/live/wave-forecast.json, see prepare_site_release.py). Nothing is published if the check fails or
# if the issue is not newer than the published one, so it is safe to run twice.
#
# The work folder holds sync_wave_forecast.py, known_hosts (GitHub's published host key) and key, an SSH key made on that
# server which can write to that one repository and to nothing else. The key never leaves the server.
# To turn it off: put a file named STOP in the work folder.
live=$1 work=$2 python=${PYTHON:-python3} remote=${REMOTE:-ssh://git@ssh.github.com:443/sigaihealth/ocean-wave-forecast.git}
say() { echo "$(date -u +%FT%TZ) $*"; }
cd "$work" || exit 1
[ -e STOP ] && { say "STOP file present, nothing done"; exit 0; }
exec 9> lock
flock -n 9 || { say "another run is at work, nothing done"; exit 0; }
export PYTHONDONTWRITEBYTECODE=1 GIT_TERMINAL_PROMPT=0
export GIT_SSH_COMMAND="ssh -F /dev/null -i '$work/key' -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=20 -o StrictHostKeyChecking=yes -o UserKnownHostsFile='$work/known_hosts'"
new=$(mktemp -d ./.new.XXXXXX) || exit 1
trap 'rm -rf "$new"' EXIT
start() { "$python" -c 'import json, sys; print(json.load(open(sys.argv[1]))["start"])' "$1"; }

if ! "$python" sync_wave_forecast.py --pack "$live" "$new/wave-forecast.json" > "$new/log" 2>&1; then
  say "not published, the newest issue failed its checks: $(tail -n 1 "$new/log")"
  exit 1
fi
this=$(start "$new/wave-forecast.json") || exit 1

publish() {
  if [ ! -d repo/.git ]; then rm -rf repo; timeout 120 git clone -q --depth 1 --branch main "$remote" repo || return 1; fi
  timeout 120 git -C repo fetch -q --depth 1 origin main && git -C repo reset -q --hard FETCH_HEAD || return 1
  if [ -f repo/wave-forecast.json ]; then
    there=$(start repo/wave-forecast.json) || return 1
    # the times are written alike (2026-12-24T18:00Z), so their order as text is their order in time
    if [[ ! "$this" > "$there" ]]; then say "nothing newer: the forecast from $there is published"; return 0; fi
  fi
  cp "$new/wave-forecast.json" repo/wave-forecast.json
  git -C repo add wave-forecast.json &&
    git -C repo -c user.name="SIG.AI Ocean" -c user.email="ocean@sig.ai" commit -q -m "Forecast from $this" &&
    timeout 120 git -C repo push -q origin HEAD:main || return 1
  say "published the forecast from $this"
}
for try in 1 2 3; do
  publish 9>&- && exit 0
  say "try $try failed"
  [ $try = 3 ] || sleep "${WAIT:-20}"
done
exit 1
