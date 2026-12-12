#!/usr/bin/env bash
set -euo pipefail

main() {
usage="usage: scripts/cloud_sft.sh <dataset> --run <name> --recipe <path> [--train \"<run_sft.py overrides>\"] [--draft \"<copium drafts args>\"] [--max-hours <h>]"
dataset=${1:?$usage}
shift
run=""
recipe=""
train=""
draft=""
max_hours=2
while (($#)); do
  case $1 in
    --run) run=$2; shift 2 ;;
    --recipe) recipe=$2; shift 2 ;;
    --train) train=$2; shift 2 ;;
    --draft) draft=$2; shift 2 ;;
    --max-hours) max_hours=$2; shift 2 ;;
    *) echo "$usage" >&2; exit 2 ;;
  esac
done

cd "$(dirname "$0")/.."
offers="gpu_name=RTX_PRO_6000_WS num_gpus=1 cuda_max_good>=13.2 reliability>0.98 inet_down>500 disk_space>=150 inet_up>=200 datacenter=true rentable=true"
image=nvidia/cuda:13.2.1-cudnn-devel-ubuntu24.04
[[ -n $run && -n $recipe ]] || { echo "$usage" >&2; exit 2; }
adapter=outputs/$run
instance=""
rejected=${COPIUM_REJECTED_OFFERS:-/tmp/copium-rejected-offers}
ssh_wait=${COPIUM_SSH_WAIT_SECONDS:-600}
touch "$rejected"
credit_check=${COPIUM_CREDIT_CHECK_SECONDS:-60}
credit() { vastai show user --raw | python3 -c "import json, sys; print(f\"{json.load(sys.stdin)['credit']:.2f}\")"; }
below() { python3 -c "import sys; sys.exit(not float(sys.argv[1]) < float(sys.argv[2]))" "$1" "$2"; }

destroy() {
  [[ -n $instance ]] || return 0
  vastai destroy instance "$instance" -y || true
  if vastai show instances --raw | python3 -c "import json, sys; sys.exit(0 if any(i['id'] == $instance for i in json.load(sys.stdin)) else 1)"; then
    echo "INSTANCE $instance STILL BILLING: run vastai destroy instance $instance -y" >&2
    exit 1
  fi
  echo "destroyed instance $instance"
}
trap destroy EXIT

ssh_opts=(-o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=/tmp/copium-known_hosts -o ServerAliveInterval=30 -o ConnectTimeout=10)
on() { ssh "${ssh_opts[@]}" -p "$port" "$host" "$@"; }
quiet() { on "printf '%s\\n' @@copium@@; $1" | python3 -c "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read().split(b'@@copium@@\\n', 1)[1])"; }
now() { python3 -c "import time; print(time.time())"; }

rent() {
  local created deadline url
  created=$(vastai create instance "$offer" --image "$image" --disk 150 --ssh --direct --label copium --cancel-unavail --raw) || { echo "offer $offer was taken: $created" >&2; return 1; }
  instance=$(python3 -c "import json, sys; print(json.loads(sys.argv[1])['new_contract'])" "$created")
  echo "rented instance $instance from offer $offer"
  deadline=$((SECONDS + ssh_wait))
  until [[ $(vastai show instance "$instance" --raw | python3 -c "import json, sys; print(json.load(sys.stdin)['actual_status'])") == running ]] &&
    url=$(vastai ssh-url "$instance") && host=${url#ssh://} && port=${host##*:} && host=${host%:*} &&
    on true; do
    ((SECONDS < deadline)) || { echo "offer $offer: instance $instance did not answer ssh within $ssh_wait seconds" >&2; return 1; }
    sleep 10
  done
}

right_gpu() {
  local gpu gpu_name gpu_ram num_gpus
  gpu=$(vastai show instance "$instance" --raw | python3 -c "import json, sys; i = json.load(sys.stdin); print(i['gpu_name'], i['gpu_ram'], i['num_gpus'], sep='|')")
  IFS='|' read -r gpu_name gpu_ram num_gpus <<< "$gpu"
  if [[ $gpu_name == "RTX PRO 6000 WS" && $num_gpus == 1 ]] && ((${gpu_ram%.*} >= 90000)); then
    echo "offer $offer rented $gpu_name with $gpu_ram MB"
    return 0
  fi
  echo "offer $offer rented $gpu_name with $gpu_ram MB, not an RTX PRO 6000 WS" >&2
  return 1
}

downloads_fast() {
  local probe start rate
  probe=$(mktemp)
  on "head -c 67108864 /dev/urandom > /root/copium-probe"
  start=$(now)
  on "cat /root/copium-probe" > "$probe"
  rate=$(python3 -c "import os, sys, time; print(round(os.path.getsize(sys.argv[1]) / 1e6 / (time.time() - float(sys.argv[2])), 1))" "$probe" "$start")
  rm -f "$probe"
  if python3 -c "import sys; sys.exit(float(sys.argv[1]) < 5)" "$rate"; then
    echo "offer $offer downloads at $rate MB/s"
    return 0
  fi
  echo "offer $offer downloads at $rate MB/s, below 5 MB/s" >&2
  return 1
}

drafts_back() {
  mkdir -p "data/datasets/$dataset/dpo"
  rsync -a -e "$rsync_ssh" "$host:/root/copium/data/datasets/$dataset/dpo/held_out.jsonl" "data/datasets/$dataset/dpo/held_out.jsonl"
}

stop_round() {
  echo "$1" >&2
  drafts_back || true
  exit 1
}

start=$(now)
credit=$(credit)
for pick in $(vastai search offers "$offers" -o 'dph+' --raw | python3 -c "import json, sys; rejected = set(open(sys.argv[1]).read().split()); print(*[f\"{o['id']}:{o['dph_total']:.2f}\" for o in json.load(sys.stdin) if str(o['id']) not in rejected][:3])" "$rejected"); do
  offer=${pick%%:*}
  dph=${pick#*:}
  left=$(python3 -c "import sys; print(f'{float(sys.argv[1]) - float(sys.argv[2]) * float(sys.argv[3]):.2f}')" "$credit" "$dph" "$max_hours")
  if below "$left" 3; then
    echo "offer $offer at \$$dph/h for $max_hours h leaves \$$left, under the \$3.00 floor" >&2
    continue
  fi
  rent && right_gpu && downloads_fast && break
  if [[ -n $instance ]]; then
    destroy
    instance=""
    echo "$offer" >> "$rejected"
  fi
done
[[ -n $instance ]] || { echo "no RTX PRO 6000 WS offer could be rented with a fast download and \$3.00 left after $max_hours h" >&2; exit 1; }
rsync_ssh="ssh ${ssh_opts[*]} -p $port"

on "apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq rsync curl > /dev/null"
git ls-files -z --cached --others --exclude-standard | rsync -az --from0 --files-from=- -e "$rsync_ssh" . "$host:/root/copium/"
rsync -azR -e "$rsync_ssh" "data/datasets/$dataset" "$host:/root/copium/"
on "cd /root/copium && TRAIN_ARGS=$(printf %q "$train") DRAFT_ARGS=$(printf %q "$draft") RECIPE=$(printf %q "$recipe") DATASET=$(printf %q "$dataset") RUN=$(printf %q "$run") nohup bash -c 'bash scripts/remote_sft.sh > run.log 2>&1; echo \$? > exit_code' > /dev/null 2>&1 &"

offset=0
chunk=$(mktemp)
checked=0
while true; do
  if ((SECONDS - checked >= credit_check)); then
    checked=$SECONDS
    credit=$(credit)
    below 3 "$credit" || stop_round "credit \$$credit reached the \$3.00 floor: stopping the round"
  fi
  below "$max_hours" "$(python3 -c "import sys, time; print((time.time() - float(sys.argv[1])) / 3600)" "$start")" && stop_round "round passed $max_hours h: stopping"
  finished=0
  on "test -f /root/copium/exit_code" && finished=1
  if quiet "tail -c +$((offset + 1)) /root/copium/run.log" > "$chunk"; then
    cat "$chunk"
    offset=$((offset + $(wc -c < "$chunk")))
  fi
  ((finished)) && break
  sleep 5
done
code=$(quiet "cat /root/copium/exit_code")
((code == 0)) || { echo "remote_sft.sh exited $code" >&2; exit "$code"; }

drafts_back
mkdir -p "$adapter"
rsync -a --exclude='checkpoint-*' -e "$rsync_ssh" "$host:/root/copium/$adapter/" "$adapter/"
}

main "$@"; exit
