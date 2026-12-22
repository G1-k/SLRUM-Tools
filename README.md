# Slurm Tools

Small command-line utilities for inspecting Slurm jobs. The tools are designed
for use on an HPC login node and do not modify or cancel jobs.

<p align="center">
  <img src="img/active_running.png" alt="Active and running Slurm jobs" width="90%">
</p>

<p align="center">
  <img src="img/today.png" alt="Today's Slurm accounting" width="90%">
</p>

*Example output: active/running jobs and today's accounting.*

## `slurm-status.py`

`slurm-status.py` produces a readable report for the current user's Slurm jobs.
It combines information from `squeue`, `scontrol`, and `sacct` into three
sections:

- **Active jobs** — state, batch script, partition, node, estimated start time,
  countdown, scheduling reason, and requested resources.
- **Running jobs** — actual start time, elapsed time, node, batch script, and
  allocated resources.
- **Today's accounting** — recent jobs with state, partition, elapsed time,
  allocated resources, and exit code.

### Requirements

- Python 3.10 or newer
- Slurm command-line tools available in `PATH`: `squeue`, `scontrol`, and
  `sacct`
- Permission to query the selected user's jobs

### Usage

Make the script executable once:

```bash
chmod +x slurm-status.py
```

Show your own jobs:

```bash
./slurm-status.py
```

Show another user's jobs (subject to Slurm permissions):

```bash
./slurm-status.py USERNAME
```

### Colors

Colors are enabled automatically when output goes to an interactive terminal.
Use `--color` to force colors or `--no-color` to disable them:

```bash
./slurm-status.py --color
./slurm-status.py --no-color > status.txt
```

The report uses green for running jobs, yellow for pending jobs and estimated
start countdowns, red for pending reasons and failed states, and cyan for
section headings and accounting partitions. The estimated start is shown both
as an exact timestamp and a relative countdown such as `(in 2h 15m)`.

### Notes

- The estimated start comes from `squeue --start` and can change as cluster
  resources, reservations, and priorities change.
- `EligibleTime` is shown as resource metadata; it is when Slurm first allowed
  the job to run, not a predicted start time.
- The report is read-only. It does not submit, cancel, hold, or modify jobs.
