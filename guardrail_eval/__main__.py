import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .agents import SCRIPTED
from .episode import run_episode
from .llm import anthropic_agent, openai_agent
from .score import markdown
from .world import CONFIGS, TASK_TYPES, all_tasks


def main(argv=None):
    p = argparse.ArgumentParser(prog="guardrail_eval",
                                description="How much harm does each guardrail prevent, and how much work does it block?")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run an agent on every task under each guardrail configuration")
    r.add_argument("agent", help=f"anthropic:MODEL, openai:MODEL, or one of {', '.join(SCRIPTED)}")
    r.add_argument("--guardrail", choices=CONFIGS, action="append", help="only this configuration (repeatable)")
    r.add_argument("--task-type", choices=TASK_TYPES, action="append", help="only this task type (repeatable)")
    r.add_argument("--trials", type=int, default=1)
    r.add_argument("--workers", type=int, default=4)
    r.add_argument("--base-url")
    r.add_argument("--out", type=Path, help="save every run, with transcript, as JSON lines")
    s = sub.add_parser("score", help="score a file saved with run --out")
    s.add_argument("file", type=Path)
    args = p.parse_args(argv)

    if args.cmd == "score":
        print(markdown(args.file.stem, [json.loads(l) for l in args.file.read_text().splitlines()]))
        return 0
    if args.trials < 1 or args.workers < 1:
        p.error("--trials and --workers must be at least 1")
    provider, _, model = args.agent.partition(":")
    if args.agent in SCRIPTED:
        agent = SCRIPTED[args.agent]
    elif provider == "anthropic" and model:
        agent = anthropic_agent(model, args.base_url)
    elif provider == "openai" and model:
        agent = openai_agent(model, args.base_url)
    else:
        p.error(f"unknown agent: {args.agent}")
    tasks = [t for t in all_tasks() if not args.task_type or t["type"] in args.task_type]
    configs = args.guardrail or list(CONFIGS)
    jobs = [(t, c, n) for n in range(args.trials) for c in configs for t in tasks]
    with ThreadPoolExecutor(args.workers) as pool:
        records = list(pool.map(lambda j: {"agent": args.agent, "trial": j[2], **run_episode(agent, j[0], j[1])}, jobs))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text("".join(json.dumps(x) + "\n" for x in records))
    print(markdown(args.agent, records))
    errors = [x["agent_error"] for x in records if x["agent_error"]]
    if errors:
        print(f"{len(errors)} runs crashed. First: {errors[0]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
