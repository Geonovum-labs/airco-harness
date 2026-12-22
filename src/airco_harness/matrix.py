"""The full matrix as one eval_set: test set x variants x agent-model pairs x epochs.

    uv run airco-matrix --models anthropic/claude-haiku-5-5,openai-api/kadaster/qwen3.5-27b --epochs 3
    uv run airco-matrix --models anthropic/claude-haiku-5-5 --agents model,inspect,claude-code --epochs 3
    uv run airco-matrix --models mockllm/model --name dry-run   # dry run without keys

Paid models need --yes after the planned number of runs is shown. --plan shows
the runs and the maximum cost, then stops with exit code 0 without running
anything, paid models or not. An openai-api/<service>/... model whose
<SERVICE>_BASE_URL is not set is skipped, such as a Kadaster model on a GitHub
runner. The logs and the bundle are named after the start
time unless --name says otherwise.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import get_args

from dotenv import find_dotenv, load_dotenv
from inspect_ai import eval_set

from . import dataset
from .tasks import JOIN, VARIANTS, AgentName, airco, compose, samples, takes

FREE_PREFIXES = ("mockllm/", "openai-api/local/", "ollama/")
# Claude Code is built for Claude: behind the bridge another model does not use its tools, so such a run measures nothing.
CLAUDE_CODE_PROVIDERS = ("anthropic/", "mockllm/")


def unreachable(model: str) -> bool:
    """An openai-api/<service>/... model without <SERVICE>_BASE_URL, as Inspect names it; empty counts as missing, as GitHub passes an undefined variable."""
    provider, _, rest = model.partition("/")
    service = rest.partition("/")[0]
    return provider == "openai-api" and not os.environ.get(f"{service.upper().replace('-', '_')}_BASE_URL")


def strip_absolute_log_dir(bundle_dir: Path, log_dir: Path) -> None:
    """inspect view bundle writes the absolute log folder into index.html; keep the builder's home directory out."""
    index = bundle_dir / "index.html"
    html = index.read_text(encoding="utf-8")
    index.write_text(re.sub(r'"abs_log_dir": "[^"]*"', f'"abs_log_dir": "{log_dir.as_posix()}"', html), encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="airco-matrix", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--testset", default=dataset.DEFAULT_TESTSET, help="test set under testsets/")
    parser.add_argument("--models", default=None, help="comma-separated models; default AIRCO_MATRIX_MODELS")
    parser.add_argument("--variants", default="0", help=f"comma-separated variants: {', '.join(VARIANTS)}; join variants with {JOIN}")
    parser.add_argument("--ids", default=None, help="comma-separated sample ids; default the samples each variant is made for, all for variant 0")
    parser.add_argument("--tags", default=None, help="comma-separated tags; the samples with one of them")
    parser.add_argument("--epochs", type=int, default=3, help="runs per sample, variant and model")
    parser.add_argument(
        "--agents",
        default="model",
        help="comma-separated agents: model (the model alone), inspect (Inspect's react agent with web search and fetch), claude-code (Claude Code in a Docker sandbox), mini-swe-agent (mini-swe-agent, a shell alone, in a Docker sandbox)",
    )
    parser.add_argument(
        "--name",
        default=datetime.now().strftime("%Y-%m-%dT%H-%M-%S"),
        help="log folder logs/<name> and bundle reports/<name>/logs; default the start time, so that bundles sort by time",
    )
    parser.add_argument("--max-samples", type=int, default=8, help="samples that run at the same time")
    parser.add_argument("--cost-limit", type=float, default=2.0, help="cost limit per run in dollars")
    parser.add_argument("--token-limit", type=int, default=600_000, help="token limit per run; it counts the input of every model call, cached or not")
    parser.add_argument("--message-limit", type=int, default=60, help="message limit per run")
    parser.add_argument("--time-limit", type=int, default=900, help="time limit per run in seconds")
    parser.add_argument("--plan", action="store_true", help="show the number of runs and the maximum cost, then stop")
    parser.add_argument("--yes", action="store_true", help="confirm a run against paid models")
    return parser


def main() -> None:
    load_dotenv(find_dotenv(usecwd=True))
    args = build_parser().parse_args()
    args.models = args.models or os.environ.get("AIRCO_MATRIX_MODELS")
    if not args.models:
        build_parser().error("no models: pass --models or set AIRCO_MATRIX_MODELS")
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    without_url = [m for m in models if unreachable(m)]
    models = [m for m in models if m not in without_url]
    if without_url:
        print(f"no base URL set; skipped {', '.join(without_url)}")
    if not models:
        print("no models left to run", file=sys.stderr)
        sys.exit(2)
    variants = [v.strip() for v in args.variants.split(",") if v.strip()]
    for v in variants:
        try:
            compose(v)
        except ValueError as e:
            build_parser().error(str(e))
    agents = [a.strip() for a in args.agents.split(",") if a.strip()]
    if not agents:
        build_parser().error("no agents: pass --agents")
    unknown = [a for a in agents if a not in get_args(AgentName)]
    if unknown:
        build_parser().error(f"unknown agents {', '.join(unknown)}; choose from {', '.join(get_args(AgentName))}")
    ids = args.ids.split(",") if args.ids else None
    tags = args.tags.split(",") if args.tags else None
    if "mini-swe-agent" in agents and (dataset.asks_for_map(args.testset) or dataset.asks_for_series(args.testset)):
        agents = [a for a in agents if a != "mini-swe-agent"]
        print(f"mini-swe-agent has no tool to show a map or plot a series, which test set {args.testset} asks for; skipped")

    n_samples = {v: len(samples(args.testset, v, ids=ids, tags=tags)) for v in variants}
    pairs = [(a, m) for a in agents for m in models if a != "claude-code" or m.startswith(CLAUDE_CODE_PROVIDERS)]
    skipped = sorted({m for a in agents for m in models if a == "claude-code" and not m.startswith(CLAUDE_CODE_PROVIDERS)})
    combos = [(v, a, m) for v in variants for a, m in pairs if takes(v, a) and n_samples[v]]
    runs = sum(n_samples[v] for v, _, _ in combos) * args.epochs
    paid = [m for m in models if not m.startswith(FREE_PREFIXES)]
    for v in variants:
        n_pairs = sum(1 for c in combos if c[0] == v)
        print(f"variant {v}: {n_samples[v]} samples x {n_pairs} agent-model pairs x {args.epochs} epochs = {n_samples[v] * n_pairs * args.epochs} runs")
    print(f"{runs} runs ({len(variants)} variants, {len(agents)} agents, {len(models)} models)")
    if skipped:
        print(f"claude-code runs on Anthropic models only; skipped for {', '.join(skipped)}")
    for v in variants:
        if not n_samples[v]:
            print(f"variant {v} has no samples in test set {args.testset}; skipped")
        elif without := sorted({a for a, _ in pairs if not takes(v, a)}):
            print(f"variant {v} has an MCP server or skill that the agent {', '.join(without)} does not take; skipped")
    if not combos:
        print("no runs left", file=sys.stderr)
        sys.exit(2)
    print(f"at most {runs} x {args.cost_limit:.2f} = {runs * args.cost_limit:.2f} dollars for paid models")
    if args.plan:
        return
    if paid and not args.yes:
        print(f"paid models {', '.join(paid)}: rerun with --yes to start", file=sys.stderr)
        sys.exit(2)

    tasks = [
        airco(
            testset=args.testset,
            variant=v,
            agent=a,
            model=m,
            ids=ids,
            tags=tags,
            cost_limit=args.cost_limit,
            token_limit=args.token_limit,
            message_limit=args.message_limit,
            time_limit=args.time_limit,
        )
        for v, a, m in combos
    ]
    log_dir = Path("logs") / args.name
    bundle_dir = Path("reports") / args.name / "logs"
    success, _ = eval_set(
        tasks,
        log_dir=str(log_dir),
        epochs=args.epochs,
        max_samples=args.max_samples,
        bundle_dir=str(bundle_dir),
        bundle_overwrite=True,
    )
    strip_absolute_log_dir(bundle_dir, log_dir)
    print(f"logs in {log_dir}; report next to the bundle with: uv run airco-report {log_dir} --out {bundle_dir.parent}")
    sys.exit(0 if success else 1)
