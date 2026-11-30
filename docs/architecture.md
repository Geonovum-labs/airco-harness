# Architecture of the harness

The harness has to answer one question. Does a different publication form of a standard help an agent more than the current publication? A measurement answers it only if everything except the publication form stays the same, and only if someone else can check it. Those two requirements explain most of the choices below. For now the harness measures the baseline: how agents do with the standard as it is published today.

## Three parts of the repo

**Data.** The source files are in `sources/`, the reference models in `reference-models/`, and the test sets in `testsets/`. Each of these has a folder per standard or, for test sets, per test set. All of it is in git, with a checksum per file. Names, values and text from BGT and IMGeo stay in Dutch, as the standard defines them. Everything the harness adds is in English.

**Core.** `validators/` holds everything that sets a score: the scoring rules, the code that builds and reads the reference model, and the code that fetches sources. No file in it imports Inspect.

**Inspect-specific code.** `src/airco_harness/` turns the core into a measurement in Inspect. It has the task, the agents, the thin scorers around the rules, the matrix, the report, the rescoring, the log check and the site.

The split comes from the tooling note. Inspect depends on one maintainer and changes fast. If Inspect turns out to be the wrong choice, the core moves to another harness. That move means redoing the task, the agents and the logs, but not the test set or the rules.

## The path of a run

1. `airco()` in `src/airco_harness/tasks.py` builds the task for one test set, one variant and one agent. It loads the samples and writes the test set, the variant and the agent to the task metadata.
2. For each sample, Inspect starts the agent with the question as the user message. The agent `model` is `react()` without a system prompt, without tools and without a submit tool, so the model answers and is done. The agent `inspect` is `react()` as Inspect ships it, with Inspect's `web_search()` and the harness's `fetch`. The agent `claude-code` is Claude Code in a Docker sandbox, with its own prompt and tools; its model calls go through Inspect.
3. The last assistant message is the answer. The scorer `quality` applies the rule from `expected.json`, and the scorer `source` classifies the URLs of the tool calls in the conversation against the allowlist.
4. Inspect writes the log. `airco-report` reads the logs through `inspect_ai.analysis`, `airco-rescore` rescores the runs, `airco-logcheck` checks the logs before publication, and `airco-pages` builds the site.

## The variants and the agents

A variant is a form in which the standard is published. Which forms there will be, and how many, is for the assessment framework to define. Variant 0 is the standard as it is published today, and the agent finds it or not. Variants `mcp-groundwater-monitoring` and `mcp-bag-ldproxy` add an MCP server, on BRO groundwater data and on the BAG of Amersfoort, to the tools of variant 0, so that the server is the one difference; they are made for the samples tagged `groundwater` and `bag`. Variant `mcp-bgt-wijkenbuurten-subsurface` adds three servers at once, the BGT, the CBS buurten and the subsurface models, for the samples tagged `bgt`. Variant `mcp-dsfl-context` adds a server that answers what a standard says about its own elements; no sample is made for it yet. Variant `skill-metadata` adds a skill instead of a server: the metadata skill of github.com/Bakkej/skills-metadata, which leads an agent from glossaries and catalogs to a dataset and its access route. Like variant 0 it is made for every sample. Variant `skill-mim` adds the MIM interpret skill of github.com/Geonovum-labs/skills-mim, which reads a MIM-conformant information model to interpret the data it describes; `skill-metadata+skill-mim` gives both. Variant `skill-mcp-bag-bgt-dso-subsurface` adds the skill of the dsfl-ai servers themselves, the route from a question to an answer and the pitfalls per server; it is made to join with an MCP variant, as in `mcp-bgt-wijkenbuurten-subsurface+skill-mcp-bag-bgt-dso-subsurface`. The variants are entries of `VARIANTS` in `tasks.py`, each server named as a user would name it, and `eval.metadata` holds the entry a run used, with the pinned images or the URLs of its servers and the origin and commit of its skills.

Variants join with a plus. `mcp-dsfl-context+skill-metadata` gives the servers of the one and the skills of the other, on the samples the MCP variant is made for, so a measurement can hold a server alone, a skill alone and the two together against variant 0. The joined name is the variant in the log, the report and the site.

A skill is a directory in a repository at the commit its `AgentSkill` names. A task fetches that commit into `.skills/` the first time it needs it and reuses it after; the commit names the content exactly, because git checks every object it fetches against its hash. The skills are not copied into this repository, so a run depends on GitHub keeping the commit. A skill can point at directories beside its own, such as the MIM skill at `../mim-core/`; `beside` names them, and they are installed next to it. A skill's directory is installed under the name in its frontmatter, as the Agent Skills specification requires: the MIM skill's directory is `mim-interpret` and its name `geonovum-mim-interpret`, and under `mim-interpret` Claude Code 2.1.304 did not offer it (20 November 2026). Claude Code gets the directories in the project's `.claude/skills`, as a user copies it there; Inspect SWE's own `skills` option is not used, because it copies only `SKILL.md`, `scripts/`, `references/` and `assets/`, and a skill can point at other files. The agent `inspect` gets Inspect's `skill()` tool unchanged, on a `local` sandbox (a temporary directory on the host), with each skill read from its `SKILL.md` as it is; Inspect reads a skill directory only when its name is the name in the frontmatter, which the MIM skill's (`geonovum-mim-interpret` in `mim-interpret`) is not. That tool hands the model the `SKILL.md` text and nothing else: the agent `inspect` has no tool to read a skill's other files or run its scripts. A skill that leans on its references therefore gives the agent `inspect` less than it gives Claude Code. The source scorer records which skills a run loaded with a skill tool, and the report shows per run `skills` and per group `skill_used`, the share of runs that loaded one; a run that only reads a `SKILL.md` as a file does not count.

A server that runs on the host names its image, pinned by digest, and the `serverInfo.version` that image reports; the harness checks that version when it connects, so the version in the log identifies the server. The servers of bag.ldproxy.net (`bag`, `bgt`, `wijkenbuurten`) run on the host too: one ldproxy, pinned by digest, with the configuration and the data of github.com/cportele/dsfl-ai at a commit, which the server names as its `config`. `airco-servers` starts only the host servers of the variants of a measurement. A variable such as `AIRCO_SUBSURFACE_MODELS_URL` points the variant at another URL, but not at another version; see [Running](running.md#servers-on-the-host).

What differs is the agent, because the baseline is what a user gets from the agent the user has:

| Agent | What answers | Setup |
| --- | --- | --- |
| `model` | The model alone. No system prompt, no tools. The floor: what the model knows from its training | 1 |
| `inspect` | Inspect's own agent, with Inspect's prompt, web search and fetch. The same loop for every model, so a model that Claude Code is not built for still gets a fair agent | 1 |
| `claude-code` | Claude Code, with its own system prompt and tools, so it can search the web and read the catalog as it would for a user. Anthropic models only, because it is built for them | 2 |

Earlier versions of the harness had more: variant 0a, where the harness handed the agent the URLs of the catalogs and a `fetch` tool with a recording for repeat runs, and two trial forms (the catalogs as markdown per chapter, and the MIM model as MIM-XML and SKOS). They were taken out on 20 October 2026, because the forms are not defined yet and handing the URLs is already an intervention. They are archived in the project's working notes, outside this repo.

## Why the harness has no system prompt of its own

An agent depends as much on its agent harness as on its model. With the same model, a different system prompt, different tools or different context management gives a different result. A system prompt written by the harness would therefore be a third thing under test, next to the model and the publication. The agent `model` has none, and Inspect's own default additions to the prompt of `react()` are switched off for it, so the conversation is the question and the answer. The agent `inspect` has Inspect's prompt, unchanged, as the one neutral reference that every model gets alike; it stands for no user. On a variant with an MCP server, the server's own instructions come before that prompt, verbatim and in the form Claude Code uses, because an MCP client passes them to the model and a server may explain its data there and nowhere else. They are the server's text, not the harness's. Inspect's MCP client drops them, so the harness reads them from the session. Claude Code brings its own prompt, and that prompt is part of what is measured, because it is what a user has.

## Why sources are in git

A third party has to get the same score, even if the source changes in the meantime. For the 2020 catalogs, the server of docs.geostandaarden.nl reports a modification date of 16 October 2026, so the files change even when the standard does not. The repo therefore holds the source files the reference model is built from, each with a checksum. The MIM XSD and the schemas it imports are in the repo too, so validation needs no network. `airco-sources` fetches them and records origin and sha256 in `sources/sources.lock.json`; `airco-sources --check` verifies the files on disk.

This costs space in the repo and leaves a license question open, because the Geonovum repos that the files come from have no license file. The cost is worth paying. Without vendored sources, nobody can check whether a later rescore used the same reference model.

What an agent read on the web is in the log, as the content of its tool calls, so rescoring sees what the agent saw. A repeat run sees the live web, which may have changed; that is accepted, because models are not deterministic either.

## Why answers are JSON

A free-text answer needs a model grader, and a model grader can be influenced. So the samples ask for a JSON answer with fixed keys and a schema per question. `correct` is then a comparison and not a judgment, and rescoring always gives the same result.

That has a price. The question reads less like a user's question, and a model that misses the format gets `parseable` 0 instead of a score for its content. For a proof of concept that has to show repeatability, determinism weighs more. A model grader can come later, as a second metric for open explanations.

The format also changes what an agent does. With "Antwoord met alleen een JSON-object …" in the question, Claude Code with Sonnet answered `dsfl-17` from memory at once in 3 of 3 runs, without a skill or a search; with the question alone it loaded the MIM skill and read the catalogs in 3 of 3 (20 November 2026). So a sample can keep its question as a user asks it and put the format in `format`. The agent then answers the question, and the harness asks for the format in the same conversation once the agent is done: the agent `model` and Claude Code take a second turn (Claude Code resumes its session), and the agent `inspect` a second `react()` with only its submit tool, so that its prompt is in the conversation once and it looks nothing up. The answer scored is the last one. A sample without `format` still asks for it in the question.

A format request can still teach the agent the answer, so it refers only to what the agent wrote ("in dezelfde woorden als hierboven") and asks it to look nothing up. The rule checks that too: each value of a field in `grounded_fields` must be named already in the agent's text before the request, or the answer is not correct. The check is a text comparison and so repeatable. Claude Code keeps its tools in the second turn; the score records how many it used there as `format_tool_calls`.

A question that asks to show something on the map is the exception: a citizen asks it as a citizen would, with no format. The agents `inspect` and `claude-code` then get the tool `show_on_map`, the map a chat app offers, and the answer is the GeoJSON of the last successful call, given inline or as a URL that the tool fetches once and records in the sample store. The rule `map` matches its places to the panden of a vendored BAG extract, so the score is still a comparison. Only a test set with such a question gets the tool, so the tools of the other test sets stay as they were.

## Why the sample is the unit

Epochs on the same sample are not new observations. They ask the same question again. So `airco-report` first averages each sample over its epochs, and then takes the mean and the standard error over the samples. At three epochs, a calculation over single runs would make the standard error smaller by a factor of about the square root of 3 (1.7), and differences would look stronger than they are.

A run that hits a limit gave no answer, so it counts as a wrong answer, with the scores Inspect gave it and 0 where it gave none. Leaving such runs out would flatter a model that loops instead of answering. A run that ends in an error is the harness or the connection failing, so it is counted separately and left out of the averages. The working group confirms this agreement before the baseline measurement.

## What a log records

Inspect writes one `.eval` file per task and model, with the conversation, every event and the scores. It also records the git commit of the checkout and whether the checkout had uncommitted changes, under `eval.revision`. Everything a run depends on is in git: the test set, the reference model, the agent code, the scorers and the sources. So the commit identifies all of it, and a run has to be made from a committed checkout. `airco-rescore` warns when the checkout is not at the commit of the run, or when the run or the checkout has uncommitted changes. The site reads the commit too: it draws the map of a run against the expected outcome and the BAG extract at the commit in the log, because a sample id can mean another question at another commit.

Besides that, `eval.metadata` holds the versions of `airco-harness` and `inspect-ai`, the setup (1 for the agents of the harness, 2 for Claude Code), the agent, the name and version of the test set, and the variant with its definition. For a variant with an MCP server, the store of each sample holds `mcp_server`, the name, title and version from the `initialize` result of the server. Claude Code connects from its sandbox, so for that agent the harness connects itself from the host just before the agent starts. The version is then the one the host saw, a check and not proof of what the sandbox saw. For Claude Code, what it did outside the conversation, such as writing a file in its sandbox, is not in the log.

## What the harness does not do yet

The harness covers one standard. A second standard needs its sources in `SOURCES` in `validators/sources.py`, a section in `testsets/sources-allowlist.json`, a reference model, and changes where the code assumes IMGeo: `validators/refmodel.py` reads the IMGeo MIM model and the BGT and IMGeo catalogs, and `rules.refmodel()` loads the IMGeo reference model. A standard without a MIM model, such as NL-SBB, needs another source of known terms.

Other variants come once the assessment framework defines them. A new variant is an entry in `VARIANTS` in `tasks.py`, a publication form the agent can reach, and tests; a new skill is also a directory under `skills/`. An MCP server over HTTP reaches the agents `inspect` and `claude-code` through a recording proxy on the host (`mcpwire.py`), which Claude Code reaches at `host.docker.internal`; a stdio server reaches `inspect` only, because Claude Code's sandbox cannot run the server's container.

No model grader is enabled yet. Setup 3 (IDE and chat assistants) is not in the harness; other CLI agents than Claude Code are not either, although Inspect SWE offers Codex CLI and Gemini CLI the same way.
