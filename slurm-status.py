#!/usr/bin/env python3
"""Readable, read-only Slurm status report for one user."""

from __future__ import annotations

import datetime as dt
import os
import subprocess
import sys
import textwrap


class Color:
    def __init__(self) -> None:
        forced = "--color" in sys.argv
        disabled = "--no-color" in sys.argv
        enabled = forced or (not disabled and sys.stdout.isatty())
        self.bold = "\033[1m" if enabled else ""
        self.cyan = "\033[36m" if enabled else ""
        self.green = "\033[32m" if enabled else ""
        self.yellow = "\033[33m" if enabled else ""
        self.red = "\033[31m" if enabled else ""
        self.blue = "\033[34m" if enabled else ""
        self.reset = "\033[0m" if enabled else ""


C = Color()


def paint(value: str, color: str) -> str:
    return f"{color}{value}{C.reset}"


def start_countdown(value: str) -> str:
    if not value or value == "N/A":
        return ""
    try:
        target = dt.datetime.fromisoformat(value).astimezone()
    except ValueError:
        return ""
    seconds = int((target - dt.datetime.now().astimezone()).total_seconds())
    if seconds < 0:
        return "(overdue)"
    hours, remainder = divmod(seconds, 3600)
    minutes = remainder // 60
    if hours:
        return f"(in {hours}h {minutes:02d}m)"
    return f"(in {minutes}m)"


def run(*args: str) -> str:
    result = subprocess.run(args, check=True, text=True, capture_output=True)
    return result.stdout.strip()


def rows(command: list[str]) -> list[list[str]]:
    output = run(*command)
    return [[field.strip() for field in line.split("|")] for line in output.splitlines() if line]


def show_jobs(user: str) -> None:
    print(paint("ACTIVE JOBS", C.cyan + C.bold))
    print(paint("───────────", C.cyan))
    fields = "%.10i|%.20P|%.24j|%.11T|%.12M|%S|%R|%.24N"
    data = rows(["squeue", "-h", "-u", user, "--start", f"--format={fields}"])
    if not data:
        print("No pending or running jobs.")
        return
    for job, partition, name, state, elapsed, start, reason, node in data:
        tokens = run("scontrol", "show", "job", job, "-o").split()
        values = {token.split("=", 1)[0]: token.split("=", 1)[1] for token in tokens if "=" in token}
        state_color = C.green if state == "RUNNING" else C.yellow
        print(f"\n{paint(f'Job {job}  {name}', C.bold)}")
        print(f"  {paint('Batch script:', C.blue)} {os.path.basename(values.get('Command', '-'))}")
        print(f"  {paint('State:', C.blue)}     {paint(state, state_color):<12}  Elapsed: {elapsed}")
        partition_color = C.green if state == "RUNNING" else C.yellow
        print(f"  {paint('Partition:', C.blue)} {paint(partition, partition_color + C.bold):<16} Node: {node or '-'}")
        countdown = start_countdown(start)
        print(f"  {paint('Estimated start:', C.blue)} {paint(start or 'N/A', C.yellow)} {paint(countdown, C.yellow)}")
        print("  " + paint("Reason:", C.blue) + "    " + paint("\n             ".join(textwrap.wrap(reason or "-", 72)), C.red))
        print("  " + paint("Resources:", C.cyan + C.bold))
        for key in ("NumCPUs", "MinMemoryNode", "TresPerNode", "TimeLimit", "Priority", "EligibleTime"):
            print(f"    {key:<16} {values.get(key, '-')}")


def show_running(user: str) -> None:
    print("\n" + paint("RUNNING JOBS", C.green + C.bold))
    print(paint("────────────", C.green))
    fields = "%.10i|%.24j|%.20P|%.11T|%.12M|%S|%.24N"
    data = rows(["squeue", "-h", "-t", "RUNNING", "-u", user, f"--format={fields}"])
    if not data:
        print("No jobs are currently running.")
        return
    for job, name, partition, state, elapsed, start, node in data:
        tokens = run("scontrol", "show", "job", job, "-o").split()
        values = {token.split("=", 1)[0]: token.split("=", 1)[1] for token in tokens if "=" in token}
        print(f"\n{paint(f'Job {job}  {name}', C.bold)}")
        print(f"  {paint('Batch script:', C.blue)} {os.path.basename(values.get('Command', '-'))}")
        print(f"  {paint('State:', C.blue)}     {paint(state, C.green):<12}  Elapsed: {elapsed}")
        print(f"  {paint('Partition:', C.blue)} {paint(partition, C.green + C.bold):<16} Node: {node or '-'}")
        print(f"  {paint('Started:', C.blue)}   {paint(start or 'N/A', C.green)}")
        print("  " + paint("Resources:", C.cyan + C.bold))
        for key in ("NumCPUs", "MinMemoryNode", "TresPerNode", "TimeLimit"):
            print(f"    {key:<16} {values.get(key, '-')}")


def show_accounting(user: str) -> None:
    print("\n" + paint("TODAY'S ACCOUNTING", C.cyan + C.bold))
    print(paint("──────────────────", C.cyan))
    output = run(
        "sacct", "-X", "-n", "-u", user, "--starttime", "today",
        "--format=JobIDRaw,JobName%24,Partition,State,Elapsed,AllocTRES%32,ExitCode",
        "--units=M", "--parsable2",
    )
    records = [line.split("|") for line in output.splitlines() if line]
    if not records:
        print("No accounting records today.")
        return
    for job, name, partition, state, elapsed, resources, exit_code in records[-10:]:
        state_color = C.green if state.startswith(("COMPLETED", "RUNNING")) else C.red if state.startswith(("FAILED", "CANCELLED", "TIMEOUT")) else C.yellow
        print(f"\n{paint(f'Job {job}  {name}', C.bold)}")
        print(f"  {paint('State:', C.blue)}       {paint(state, state_color)}")
        print(f"  {paint('Partition:', C.blue)}   {paint(partition or '-', C.cyan + C.bold)}")
        print(f"  {paint('Elapsed:', C.blue)}     {elapsed or '-'}")
        print(f"  {paint('Resources:', C.blue)}   {resources or '-'}")
        print(f"  {paint('Exit code:', C.blue)}    {exit_code or '-'}")


def main() -> None:
    user_args = [arg for arg in sys.argv[1:] if arg not in {"--color", "--no-color"}]
    user = user_args[0] if user_args else os.environ.get("USER", "")
    print(paint(f"Slurm report for {user}", C.bold))
    print(dt.datetime.now().astimezone().isoformat(timespec="seconds"))
    show_jobs(user)
    show_running(user)
    show_accounting(user)


if __name__ == "__main__":
    main()
