"""mini-swe-agent as the agent under test, through Inspect SWE.

mini-swe-agent (github.com/SWE-agent/mini-swe-agent) is a minimal agent with a
single tool, a shell, and no system prompt of its own for a task like ours
beyond how to call that tool and how to submit. It runs in the Docker sandbox
of the sample, as Claude Code does, and Inspect SWE routes every model call
through Inspect's agent bridge, so the conversation, the limits and the cost
land in the log. Unlike Claude Code it works with any model the bridge serves.

It has no MCP client, so it takes no variant with an MCP server, and no tool to
show a map or plot a series. With its shell it queries data files itself, as
for bag-bgt-portolan. A variant's skills go into the directory skills/ of its
working directory, each skill directory whole, as a user copies them there:
mini-swe-agent has no notion of skills and finds them as files.
"""

from __future__ import annotations

from pathlib import Path

from inspect_ai.agent import Agent, AgentState, agent
from inspect_ai.model import ModelName, get_model
from inspect_ai.solver import Generate, Solver, TaskState, solver
from inspect_ai.util import sandbox
from inspect_swe import mini_swe_agent

# Pinned so that a run names the version it used; raise it on purpose, with a note in the log bundle.
MINI_SWE_AGENT_VERSION = "2.4.6"
WORKDIR = "/workspace"
# The APIs whose base URL Inspect SWE points at the bridge itself.
BRIDGED_APIS = ("openai", "anthropic")


@solver
def mini_swe_setup(skills: list[tuple[str, Path]] | None = None) -> Solver:
    """Before the agent starts: an empty working directory, with the skills in skills/."""

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        await sandbox().exec(["mkdir", "-p", WORKDIR])
        for name, directory in skills or []:
            for file in sorted(f for f in directory.rglob("*") if f.is_file()):
                await sandbox().write_file(f"{WORKDIR}/skills/{name}/{file.relative_to(directory).as_posix()}", file.read_bytes())
        return state

    return solve


@agent(name="mini_swe_agent_any_model")
def mini_swe_agent_agent() -> Agent:
    """mini-swe-agent in the working directory of the sandbox, with its model calls through the bridge whatever the provider.

    Inspect SWE names the model to mini-swe-agent as <provider>/inspect, and the bridge answers it only at the base URLs of
    OpenAI and Anthropic, which it sets. For any other provider, such as openrouter, mini-swe-agent then called the provider
    itself, outside the bridge and without a key. The bridge speaks the API of OpenAI for every model, so those models go
    through it as openai/inspect.
    """

    async def execute(state: AgentState) -> AgentState:
        # mini-swe-agent's own price list does not know openai/inspect; Inspect prices every call itself.
        env = {} if ModelName(get_model()).api in BRIDGED_APIS else {"MSWEA_MODEL_NAME": "openai/inspect", "MSWEA_COST_TRACKING": "ignore_errors"}
        return await mini_swe_agent(version=MINI_SWE_AGENT_VERSION, cwd=WORKDIR, env=env)(state)

    return execute
