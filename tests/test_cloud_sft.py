import os
import subprocess
import sys
import time
from pathlib import Path

VASTAI = """
import json, os, sys
calls = os.environ["CALLS"]
args = " ".join(sys.argv[1:])
with open(calls, "a") as log:
    log.write(args + "\\n")
lines = open(calls).read().splitlines()
created = [42 + i for i, line in enumerate(l for l in lines if l.startswith("create instance"))]
if args.startswith("search offers"):
    print(json.dumps([{"id": 7, "dph_total": float(os.environ["DPH_7"])}, {"id": 8, "dph_total": 1.0}, {"id": 9, "dph_total": 1.0}]))
elif args.startswith("create instance"):
    print(json.dumps({"success": True, "new_contract": created[-1]}))
elif args.startswith("show instance "):
    wrong = sys.argv[3] in os.environ["WRONG_GPU_INSTANCES"].split()
    print(json.dumps({"actual_status": "running", "gpu_name": "RTX 5090" if wrong else "RTX PRO 6000 WS", "gpu_ram": 32607 if wrong else 97887, "num_gpus": 1}))
elif args == "show user --raw":
    credits = os.environ["CREDITS"].split()
    print(json.dumps({"credit": float(credits[min(sum(l == args for l in lines) - 1, len(credits) - 1)])}))
elif args.startswith("ssh-url"):
    print(f"ssh://root@host{sys.argv[2]}:4022")
elif args == "show instances --raw":
    print(json.dumps([{"id": i} for i in created if f"destroy instance {i} -y" not in lines]))
elif args.startswith("destroy instance") and not args.endswith(" -y"):
    print("Are you sure? [y/N]")
    sys.exit(1)
"""

SSH = """
import os, subprocess, sys, time
host, command = sys.argv[-2], sys.argv[-1]
with open(os.environ["CALLS"], "a") as log:
    log.write(f"ssh {host} {command}\\n")
if command == "true" and host in os.environ["SILENT_HOSTS"].split():
    sys.exit(255)
print("Welcome to the invented host banner", flush=True)
if command.startswith(("apt-get", "head -c")):
    pass
elif command == "cat /root/copium-probe":
    if host in os.environ["SLOW_HOSTS"].split():
        time.sleep(0.5)
        sys.stdout.write("x" * 1000)
    else:
        sys.stdout.write("x" * 64_000_000)
else:
    sys.exit(subprocess.run(["bash", "-c", command.replace("/root/", os.environ["REMOTE"] + "/")]).returncode)
"""

UV = """#!/usr/bin/env bash
echo "uv $*" >> "$CALLS"
if [[ "$*" == *"copium drafts"* ]]; then
  for line in one two three; do
    echo "step $line"
    sleep "$STEP_SECONDS"
  done
  exit "$REMOTE_EXIT"
fi
"""


def start_with_fakes(tmp_path, slow_hosts="", silent_hosts="", wrong_gpu_instances="", credits="20", dph_7=1.0, args=(), remote_exit=1, rejected="", step_seconds=0):
    repo = tmp_path / "repo"
    (repo / "scripts").mkdir(parents=True)
    (repo / "scripts" / "cloud_sft.sh").write_text(Path("scripts/cloud_sft.sh").read_text())
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    (tmp_path / "rejected").write_text(rejected)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, script in (("vastai", VASTAI), ("ssh", SSH)):
        (bin_dir / name).write_text(f"#!{sys.executable}\n{script}")
        (bin_dir / name).chmod(0o755)
    (bin_dir / "rsync").write_text('#!/usr/bin/env bash\necho "rsync $*" >> "$CALLS"\ncat > /dev/null\n')
    (bin_dir / "rsync").chmod(0o755)
    for name, script in (("uv", UV), ("nvidia-smi", "#!/usr/bin/env bash\n"), ("curl", "#!/usr/bin/env bash\necho true\n")):
        (bin_dir / name).write_text(script)
        (bin_dir / name).chmod(0o755)
    home = tmp_path / "home"
    (home / ".local" / "bin").mkdir(parents=True)
    (home / ".local" / "bin" / "env").write_text("")
    calls = tmp_path / "calls"
    remote = tmp_path / "remote"
    (remote / "copium" / "scripts").mkdir(parents=True)
    (remote / "copium" / "scripts" / "remote_sft.sh").write_text(Path("scripts/remote_sft.sh").read_text())
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "CALLS": str(calls), "SLOW_HOSTS": slow_hosts, "REMOTE_EXIT": str(remote_exit), "SILENT_HOSTS": silent_hosts, "WRONG_GPU_INSTANCES": wrong_gpu_instances, "CREDITS": credits, "DPH_7": str(dph_7), "COPIUM_CREDIT_CHECK_SECONDS": "0", "COPIUM_REJECTED_OFFERS": str(tmp_path / "rejected"), "COPIUM_SSH_WAIT_SECONDS": "0", "REMOTE": str(remote), "STEP_SECONDS": str(step_seconds), "HOME": str(home)}
    return subprocess.Popen(["bash", "scripts/cloud_sft.sh", "invented-dataset", "--run", "r2", "--recipe", "recipes/invented/sft.yaml", *args], cwd=repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True), calls


def run_with_fakes(tmp_path, **fakes):
    process, calls = start_with_fakes(tmp_path, **fakes)
    stdout, stderr = process.communicate(timeout=60)
    return subprocess.CompletedProcess(process.args, process.returncode, stdout, stderr), calls.read_text().splitlines()


def test_cloud_sft_destroys_the_instance_when_the_remote_step_fails(tmp_path):
    result, calls = run_with_fakes(tmp_path)
    assert result.returncode != 0
    assert "destroy instance 42 -y" in calls
    assert "STILL BILLING" not in result.stderr


def test_cloud_sft_replaces_an_instance_that_downloads_slowly(tmp_path):
    result, calls = run_with_fakes(tmp_path, slow_hosts="root@host42")
    assert "offer 7 downloads at" in result.stderr and "below 5 MB/s" in result.stderr
    assert "destroy instance 42 -y" in calls
    assert any(call.startswith("create instance 8 ") for call in calls)
    assert any(call.startswith("ssh root@host43 ") and "remote_sft.sh" in call for call in calls)
    assert not any(call.startswith("ssh root@host42 ") and "remote_sft.sh" in call for call in calls)
    assert "offer 8 downloads at" in result.stdout
    assert "destroy instance 43 -y" in calls


def test_cloud_sft_replaces_an_instance_that_never_answers_ssh_and_remembers_its_offer(tmp_path):
    result, calls = run_with_fakes(tmp_path, silent_hosts="root@host42", remote_exit=0)
    assert result.returncode == 0, result.stderr
    assert "destroy instance 42 -y" in calls
    assert any(call.startswith("ssh root@host43 ") and "remote_sft.sh" in call for call in calls)
    assert not any(call.startswith("ssh root@host42 ") and "remote_sft.sh" in call for call in calls)
    assert (tmp_path / "rejected").read_text().split() == ["7"]
    assert any(call.startswith("rsync -a --exclude=checkpoint-* ") and "/root/copium/outputs/r2/ outputs/r2/" in call for call in calls)
    assert any(call.startswith("uv run python scripts/run_sft.py --config recipes/invented/sft.yaml ") and "--output_dir outputs/r2" in call for call in calls)
    assert any(call.startswith("uv run copium drafts invented-dataset ") and "--adapter outputs/r2" in call for call in calls)


def test_cloud_sft_replaces_an_instance_with_another_gpu_and_remembers_its_offer(tmp_path):
    result, calls = run_with_fakes(tmp_path, wrong_gpu_instances="42", remote_exit=0)
    assert "offer 7 rented RTX 5090 with 32607 MB, not an RTX PRO 6000 WS" in result.stderr
    assert "destroy instance 42 -y" in calls
    assert (tmp_path / "rejected").read_text().split() == ["7"]
    assert any(call.startswith("create instance 8 ") for call in calls)
    assert not any(call.startswith("ssh root@host42 ") and "copium-probe" in call for call in calls)
    assert any(call.startswith("ssh root@host43 ") and "remote_sft.sh" in call for call in calls)
    assert result.returncode == 0


def test_cloud_sft_skips_an_offer_whose_estimate_breaks_the_credit_floor(tmp_path):
    result, calls = run_with_fakes(tmp_path, credits="10", dph_7=4.0, remote_exit=0)
    assert "offer 7 at $4.00/h for 2 h leaves $2.00, under the $3.00 floor" in result.stderr
    assert not any(call.startswith("create instance 7 ") for call in calls)
    assert any(call.startswith("create instance 8 ") for call in calls)
    assert (tmp_path / "rejected").read_text().split() == []
    assert result.returncode == 0


def test_cloud_sft_rents_nothing_when_no_offer_leaves_the_credit_floor(tmp_path):
    result, calls = run_with_fakes(tmp_path, credits="4.5", remote_exit=0)
    assert "offer 9 at $1.00/h for 2 h leaves $2.50, under the $3.00 floor" in result.stderr
    assert not any(call.startswith("create instance") for call in calls)
    assert result.returncode == 1


def test_cloud_sft_stops_the_round_when_the_credit_reaches_the_floor(tmp_path):
    result, calls = run_with_fakes(tmp_path, credits="20 3", remote_exit=0, step_seconds=1)
    assert "credit $3.00 reached the $3.00 floor: stopping the round" in result.stderr
    assert any(call.startswith("rsync ") and "dpo/held_out.jsonl" in call for call in calls)
    assert "destroy instance 42 -y" in calls
    assert not any("checkpoint-*" in call for call in calls)
    assert result.returncode == 1


def test_cloud_sft_stops_the_round_when_it_passes_its_max_hours(tmp_path):
    result, calls = run_with_fakes(tmp_path, credits="20", args=("--max-hours", "0"), remote_exit=0, step_seconds=1)
    assert "round passed 0 h: stopping" in result.stderr
    assert "destroy instance 42 -y" in calls
    assert result.returncode == 1


def test_cloud_sft_never_rents_a_rejected_offer(tmp_path):
    result, calls = run_with_fakes(tmp_path, rejected="7\n", remote_exit=0)
    assert result.returncode == 0, result.stderr
    assert not any(call.startswith("create instance 7 ") for call in calls)
    assert any(call.startswith("create instance 8 ") for call in calls)


def test_cloud_sft_streams_each_line_of_the_remote_log_once_in_order(tmp_path):
    result, _ = run_with_fakes(tmp_path, remote_exit=0, step_seconds=3)
    assert result.returncode == 0, result.stderr
    lines = [line for line in result.stdout.splitlines() if line.startswith("step ")]
    assert lines == ["step one", "step two", "step three"]


def test_cloud_sft_runs_its_original_steps_when_the_file_changes_mid_round(tmp_path):
    process, _ = start_with_fakes(tmp_path, remote_exit=0, step_seconds=1)
    time.sleep(1.5)
    (tmp_path / "repo" / "scripts" / "cloud_sft.sh").write_text("echo rewritten; exit 7\n" * 200)
    stdout, stderr = process.communicate(timeout=60)
    assert process.returncode == 0, stderr
    assert "rewritten" not in stdout
    assert "step three" in stdout


def test_cloud_sft_requires_a_run_name(tmp_path):
    result = subprocess.run(["bash", "scripts/cloud_sft.sh", "invented-dataset"], capture_output=True, text=True)
    assert result.returncode == 2
    assert "--run <name>" in result.stderr


def test_cloud_sft_requires_a_recipe(tmp_path):
    result = subprocess.run(["bash", "scripts/cloud_sft.sh", "invented-dataset", "--run", "r2"], capture_output=True, text=True)
    assert result.returncode == 2
    assert result.stderr == 'usage: scripts/cloud_sft.sh <dataset> --run <name> --recipe <path> [--train "<run_sft.py overrides>"] [--draft "<copium drafts args>"] [--max-hours <h>]\n'
