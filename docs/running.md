# Running the harness

How to connect a model, choose the agent, run the matrix, publish a log bundle, and rescore or repeat runs. [Getting started](getting-started.md) walks through one run with a local model first.

## Connect a model

A model needs a key in `.env`, which `.gitignore` lists, and a price in `model-costs.yaml`, which is committed. Choose the model for each run with `--model <provider>/<model>`, with a provider name from Inspect.

1. Put the key in `.env`.

	| Provider | Variable in `.env` | Example for `--model` |
	| --- | --- | --- |
	| Anthropic | `ANTHROPIC_API_KEY` | `anthropic/claude-haiku-5-5` |
	| OpenAI | `OPENAI_API_KEY` | `openai/gpt-6-luna` |
	| Google | `GOOGLE_API_KEY` | `google/gemini-3.8-flash` |
	| Mistral | `MISTRAL_API_KEY` | `mistral/mistral-small-2603` |
	| OpenAI-compatible endpoint, such as vLLM at Kadaster | `KADASTER_BASE_URL`, `KADASTER_API_KEY` | `openai-api/kadaster/<model-name>` |
	| Local Ollama | `LOCAL_BASE_URL`, `LOCAL_API_KEY` | `openai-api/local/<model-name>` |

	For `openai-api/<service>/...`, Inspect reads `<SERVICE>_BASE_URL` and `<SERVICE>_API_KEY`, with the service name in capital letters. If the endpoint needs no key, set any value, because Inspect refuses to start without one. The matrix skips such a model when `<SERVICE>_BASE_URL` is empty or missing, and stops if no model is left.

2. Check that `model-costs.yaml` has the model with its current list price, in dollars per million tokens; the header names the sources and the date the prices were read. Without a price, a task with `cost_limit` refuses to start with `cost_limit requires cost data for all models`, and the report cannot compute the cost per correct answer. For a local model or your own GPU, set 0 or an agreed rate. Commit a price change before the run, so that the log's commit holds the prices it was costed with.

	Inspect knows one price per model. For a model that charges more above a prompt length, add a `long_prompt` entry with the threshold `above` and the higher rates. Inspect then gets the higher price, so the cost limit never stops a run too late. The report prices each call by its own prompt length (input, cache write and cache read tokens), and adds `web_search` dollars for each successful server-side web search. A key the price file does not know is an error.

3. Run one sample with a low cost limit, to check the key, the endpoint and the logging.

	```bash
	uv run inspect eval airco_harness/airco -T ids=imgeo-G04-03 -T cost_limit=0.05 --model anthropic/claude-haiku-5-5
	```

The harness uses no model grader. If you add one, give it a role with `required=True`, so that Inspect does not silently fall back to the model under test, and choose a model other than the one under test.

## Choose the agent

The harness measures the baseline: the question as a user asks it, to the agent as the user has it. Three agents answer it, chosen with `-T agent=` for a task or `--agents` for the matrix, which takes any of them.

| Agent | What it is | Setup |
| --- | --- | --- |
| `model` (default) | The model alone: no system prompt, no tools. It answers from what it knows, and its last message is the answer. The floor | 1 |
| `inspect` | Inspect's own `react()` agent, with Inspect's system prompt and submit tool, the `web_search()` tool of Inspect and a `fetch` tool of the harness. The same loop for every model, so models compare on equal terms | 1 |
| `claude-code` | Claude Code with its own system prompt and tools, in a Docker sandbox. It searches and reads the web as it would for a user | 2 |
| `mini-swe-agent` | mini-swe-agent with its own prompt and a shell as its only tool, in a Docker sandbox. It works with any model | 2 |

`claude-code` runs on Anthropic models only. Through the bridge it can be served by another model, but Claude Code is built for Claude, and in the calibration runs Mistral Small 4 behind it never touched a tool, so such a run measures nothing; the matrix skips those pairs and says so. The different Claude models behind Claude Code are the comparison that makes sense there. `inspect` is the agent that puts every model on equal terms.

`inspect` searches with the search function of the model's own provider (Anthropic, OpenAI, Google and Mistral have one), so it needs no extra key. A model whose provider has none needs an external search provider and its key; see Inspect's documentation of `web_search()`.

`claude-code` needs Docker running on the machine. Inspect starts one container per sample from `src/airco_harness/sandbox/compose.yaml`, Inspect SWE installs Claude Code in it, and every model call Claude Code makes goes through Inspect, so the log holds the whole conversation including the pages Claude Code read, the limits apply, and the cost is logged. Two things in that setup are deliberate. The container has the network on, where Inspect's default sandbox has none, because Claude Code has to reach the web. And Claude Code's WebFetch preflight, a call to Anthropic that asks whether a domain is safe, is switched off in the sandbox's project settings, because behind the bridge that call cannot reach Anthropic and every WebFetch would fail; a user behind a proxy switches it off the same way. What Claude Code does outside the conversation, such as writing a file, is not in the log. The model under test is the eval model: Claude Code's requests for any Claude model are routed to it.

`mini-swe-agent` is github.com/SWE-agent/mini-swe-agent, pinned at 2.4.6, which Inspect SWE installs in the same sandbox as Claude Code and runs through the same bridge, so its model calls, limits and cost land in the log the same way. It is a CLI agent like Claude Code, but small and model-neutral: one shell, no web tools of its own beyond what it runs in that shell, such as `curl`. Inspect SWE points it at the bridge for OpenAI and Anthropic models; a model of another provider, such as `openrouter/...`, reaches the bridge through its OpenAI API, so that every call still lands in the log. It has no MCP client, so the matrix skips it for every variant with an MCP server, and no tool to show a map or plot a series, so it takes no test set that asks for one. It does take `bag-bgt-portolan`: it queries the files from its shell, installing DuckDB or another reader in its sandbox as Claude Code does. A variant's skills are in `skills/` of its working directory, as files; mini-swe-agent has no notion of skills, so whether it reads them is up to the model.

## Choose the variant

A variant is what the agent gets besides the question, chosen with `-T variant=` for a task or `--variants` for the matrix. The matrix runs variant 0 unless you name others.

| Variant | What the agent gets | Samples by default |
| --- | --- | --- |
| `0` (default) | The question alone | All |
| `mcp-groundwater-monitoring` | Variant 0 plus the groundwater monitoring MCP server on BRO data, on the host, for the agents `inspect` and `claude-code` | Those tagged `groundwater` |
| `mcp-bag-ldproxy` | Variant 0 plus the MCP server of the BAG API of ldproxy, on the host, for the agents `inspect` and `claude-code` | Those tagged `bag` |
| `mcp-dso-ldproxy` | Variant 0 plus the MCP server of the DSO API of ldproxy, workflows on the rules of the Omgevingswet that call the APIs of the DSO live, on the host, for the agents `inspect` and `claude-code`; join it with `mcp-bag-ldproxy` for what is at an address | Those tagged `dso` |
| `mcp-bgt-wijkenbuurten-subsurface` | Variant 0 plus three MCP servers: the BGT and the CBS wijken en buurten of ldproxy, and the subsurface models server, all on the host, for the agents `inspect` and `claude-code` | Those tagged `bgt` |
| `mcp-subsurface-models` | Variant 0 plus the subsurface models server alone, on the host, for the agents `inspect` and `claude-code` | Those tagged `subsurface` |
| `bag-bgt-portolan` | Variant 0 plus a skill that points at the Portolan catalog of the dsfl-ai data, GeoParquet files in a public S3 bucket, for the agent `claude-code` | Those tagged `bag` or `bgt` |
| `mcp-dsfl-context` | Variant 0 plus the semantic context MCP server of the DSFL catalog on catalog.modeldesk.io, for the agents `inspect` and `claude-code` | None yet: name `--ids` or `--tags` |
| `skill-metadata` | Variant 0 plus the metadata skill (github.com/Bakkej/skills-metadata), for the agents `inspect` and `claude-code` | All |
| `skill-mim` | Variant 0 plus the MIM interpret skill with its mim-core (github.com/Geonovum-labs/skills-mim), for the agents `inspect` and `claude-code` | All |
| `skill-mim-kennis` | Variant 0 plus the MIM knowledge skill mim-kennis of pull request 3 of skills-mim, without a copy of MIM, for the agents `inspect` and `claude-code` | All |
| `skill-mim-combi` | Variant 0 plus mim-combi of pull request 3 of skills-mim: mim-kennis with a Dutch MIM interpret skill, without a copy of MIM, for the agents `inspect` and `claude-code` | All |
| `skill-mim-kennis-original` | Variant 0 plus mim-kennis as in pull request 2 of skills-mim, with the full text of MIM 1.2 in the skill, for the agents `inspect` and `claude-code` | All |
| `skill-mim-combi-original` | Variant 0 plus mim-combi as in pull request 2 of skills-mim, with the full text of MIM 1.2 in the skill, for the agents `inspect` and `claude-code` | All |
| `skill-mcp-bag-bgt-dso-subsurface` | Variant 0 plus the skill dsfl-ai for the dsfl-ai MCP servers (github.com/cportele/dsfl-ai, v0.2.2), for the agents `inspect` and `claude-code`; made to join with an MCP variant, such as `mcp-bgt-wijkenbuurten-subsurface+skill-mcp-bag-bgt-dso-subsurface` | All |

Join variants with a plus to give an agent both: `--variants 0,skill-metadata,mcp-bgt-wijkenbuurten-subsurface,mcp-bgt-wijkenbuurten-subsurface+skill-metadata` measures the skill alone, the servers alone and the two together against variant 0. A joined variant takes the samples any of its parts is made for, so the one above takes the samples tagged `bgt`; `--ids` or `--tags` override that as for any variant. Variant 0 joins with nothing.

`mcp-bag-ldproxy` gives the agent the server `bag` of an ldproxy on the host, the configuration of bag.ldproxy.net pinned at a commit; see [Servers on the host](#servers-on-the-host). Claude Code gets it as the MCP server `bag` in its own configuration, reaches it from the sandbox, and passes the server's instructions to the model itself. The agent `model` has no tools, so the matrix skips it for every variant with an MCP server. It offers 18 tools whose definitions take about 91,000 tokens, and the token limit of a run counts them with every model call, cached or not (13 November 2026).

`mcp-bgt-wijkenbuurten-subsurface` gives the agent the servers `bgt`, `wijkenbuurten` and `subsurface-models`. The first two are APIs of the same ldproxy as the BAG server. The subsurface models image holds the GeoTOP and REGIS tiles of Amersfoort; outside them it refuses with `OUT_OF_SAMPLE_EXTENT`.

`mcp-subsurface-models` gives the agent the server `subsurface-models` of `mcp-bgt-wijkenbuurten-subsurface` alone, to join with a variant that gives the BGT and the CBS buurten in another form, such as `bag-bgt-portolan+mcp-subsurface-models`.

`bag-bgt-portolan` gives the same data as the ldproxy servers as files: the Portolan catalog of github.com/cportele/dsfl-ai-portolan, with the BAG and the BGT of Amersfoort with history, the CBS wijken en buurten 2026 and the CBS postcode areas 2024 as GeoParquet in a public S3 bucket, and an AGENTS.md per catalog and collection. What the agent gets is the skill `dsfl-ai-amersfoort-geoparquet` of that repository, which names the catalog and says to read its AGENTS.md first; without it, nothing tells the agent that the catalog exists. The agent queries the files itself, so the variant needs a query engine. Claude Code has its shell and installs DuckDB, or another reader, in its sandbox as a user would; the agent `inspect` has only `fetch`, which reads the AGENTS.md but not a Parquet file, so it does not take the variant, and the matrix skips it. The bucket is not versioned, so the variant pins the catalog by the sha256 of its `versions.json`, which `portolan push` rewrites with every build: every run checks it first and fails when the catalog changed, as for a server with another version, and `airco-servers up` stops then too. The catalog's AGENTS.md also names the APIs on bag.ldproxy.net; the source scorer shows a run that went there.

`skill-metadata` gives Claude Code the skill directory in `/workspace/.claude/skills/metadata`, where it finds the skill as a user's Claude Code would. `skill-mim` gives it `mim-interpret` as `.claude/skills/geonovum-mim-interpret`, the name in its frontmatter, and beside it `mim-core`, as the README of skills-mim asks. The MIM knowledge variants give it one directory each, `.claude/skills/mim-kennis` or `.claude/skills/mim-combi`, under the name in its frontmatter, which is also its directory's name. `skill-mcp-bag-bgt-dso-subsurface` gives it `.claude/skills/dsfl-ai` with the file `SKILL.md` of the folder `skills/` of dsfl-ai v0.2.2 alone: the combined skill, Dutch and self-contained, for all dsfl-ai servers. The folder also holds an English and an extended version and the two skills it was made from; the agent gets none of them. The skill is pinned at its own commit, independent of the tag the ldproxy servers run. The agent `inspect` gets Inspect's `skill()` tool, which hands the model the text of `SKILL.md` only, not the skill's references or examples; see [Architecture](architecture.md#the-variants-and-the-agents). A task fetches each skill at the commit named in `tasks.py` into `.skills/`, which needs git and access to GitHub the first time. To take a newer version, change the commit.

The samples tagged `verharding`, `dsfl-17` to `dsfl-19`, are made to compare an agent without skills with the same agent with both skills:

```bash
uv run airco-matrix --testset dsfl --tags verharding --variants 0,skill-metadata+skill-mim --agents inspect,claude-code ...
```

The four MIM knowledge variants measure two things, on the test set `mim` of yes/no questions about MIM 1.2 or on the data questions of the other test sets. `skill-mim-kennis` against `skill-mim-combi` compares a skill that explains MIM with one that also interprets data described with MIM. Each against its `-original` asks whether a skill needs the text of MIM inside it: the original versions hold the full text of MIM 1.2 in `bron/`, the others fetch a section on demand from the markdown of github.com/Geonovum/MIM-Werkomgeving at the commit of MIM 1.2, which needs the network the first time. The two versions differ in more than `bron/`, because pull request 3 also changed `scripts/mim.py` and `SKILL.md`, so a difference between them is not the text of MIM alone. Only Claude Code can show it: the agent `inspect` gets `SKILL.md` alone and reads neither `bron/` nor the scripts.

```bash
uv run airco-matrix --testset mim --variants 0,skill-mim,skill-mim-kennis,skill-mim-combi,skill-mim-kennis-original,skill-mim-combi-original --agents claude-code ...
```

`mcp-dsfl-context` gives the agent the server `dsfl-context` at `https://catalog.modeldesk.io/mcp/dsfl/context`, the server of the DSFL catalog (catalog.modeldesk.io/dsfl), which answers what a published information standard says about its own elements, from cards compiled from the standard. It serves the released models of that catalog: IMGeo Conceptueel, the IMGeo and BAG begrippenkaders, the NEN 3610:2022 basismodel and NL-SBB (1 December 2026); a model without a release is not served. Until 1 December 2026 the variant pointed at the server of the catalog `modeldesk`, which holds no IMGeo; no measurement used it. It is public and not pinned; it reports itself as `@modeldesk/semantic-context` 0.1.0 and offers 4 tools whose definitions take about 3,000 tokens for Sonnet (20 November 2026). No sample is made for it yet, so the matrix skips it unless `--ids` or `--tags` choose samples.

### Servers on the host

The MCP servers of github.com/sjaakd and of ldproxy run on the host from images pinned in `tasks.py`. `airco-servers` starts the ones the variants of a measurement need, and no others, and waits until each reports its pinned version. It takes the options of `airco-matrix` and reads only `--variants`:

```bash
uv run airco-servers up --variants 0,mcp-bag-ldproxy,mcp-bgt-wijkenbuurten-subsurface+skill-metadata
uv run airco-matrix --variants 0,mcp-bag-ldproxy,mcp-bgt-wijkenbuurten-subsurface+skill-metadata ...
uv run airco-servers down
```

| Server | Source | `serverInfo.version` | Host URL | Variable |
| --- | --- | --- | --- | --- |
| `groundwater-monitoring` | github.com/sjaakd, revision `bc4a2a3` | `1.0.10` | `http://localhost:18081/mcp` | `AIRCO_GROUNDWATER_MONITORING_URL` |
| `subsurface-models` | github.com/sjaakd, revision `cb6b5d6` | `1.0.13` | `http://localhost:18082/mcp` | `AIRCO_SUBSURFACE_MODELS_URL` |
| `bag` | github.com/cportele/dsfl-ai, tag `v0.2.7` | `261204105330` | `http://localhost:7080/bag/mcp` | `AIRCO_BAG_URL` |
| `dso` | github.com/cportele/dsfl-ai, tag `v0.2.7` | `261127160037` | `http://localhost:7080/dso/mcp` | `AIRCO_DSO_URL` |
| `bgt` | github.com/cportele/dsfl-ai, tag `v0.2.7` | `261204084903` | `http://localhost:7080/bgt/mcp` | `AIRCO_BGT_URL` |
| `wijkenbuurten` | github.com/cportele/dsfl-ai, tag `v0.2.7` | `261120104208` | `http://localhost:7080/wijkenbuurten/mcp` | `AIRCO_WIJKENBUURTEN_URL` |

A server of github.com/sjaakd is one container, named `airco-<server>`. The four ldproxy servers are APIs of one ldproxy with a PostGIS database, so they start together, also when a measurement needs one of them. `airco-servers` fetches github.com/cportele/dsfl-ai at the commit of tag `v0.2.7` into `.ldproxy/` and runs its own `docker-compose.yml` unchanged, with the ldproxy image and the PostGIS image by digest. The dump of Amersfoort in that repository is in Git LFS; `airco-servers` downloads its files from GitHub and checks each against the sha256 of its LFS pointer, so git-lfs is not needed. The first start restores the dump, which takes a few minutes; `down` keeps the restored database for the next start. ldproxy listens on port 7080, so that port has to be free. The workflows of `dso` call the APIs of the DSO live with the API keys `DSO_APIKEY` and `DSO_IHRAPIKEY`, which `airco-servers` takes from the environment or `.env` and passes on to Docker Compose; without them the server starts, but every workflow fails. A server that started without the keys gets them with `airco-servers down` and `up`. Its answers are those of the DSO on the day of the call, so a question on it names the date it asks about.

Both agents reach a server through the harness's recording proxy, which forwards to the host URL; Claude Code reaches the proxy from its sandbox at `host.docker.internal`. The proxy keeps every MCP message the agent sent in the sample store as `mcp_calls`: the protocol version it carried and the one the server agreed to, the client, the status, the time and any error. Claude Code's subagents are in it too. The variable sets another host URL, for example for a server you build and run yourself. Each server reports its version in `serverInfo.version`, and the harness checks it when it connects: a server that reports another version than its pin fails the run. For a server of github.com/sjaakd the version is MAJOR.MINOR from the pom with the patch from the CI run, so a run cannot meet an image other than the pinned one. For an ldproxy server it is the date of its configuration in the repository (yymmddHHMMSS); the image and the data come from the digests and the commit in `tasks.py`, which `eval.metadata` records with the variant. The `mcp_server` column records the version of every server a run met. The public servers on bag.ldproxy.net run the same configuration until it changes there; `AIRCO_BAG_URL=https://bag.ldproxy.net/bag/mcp` points a run at the public one, and the version check fails it once the public configuration has moved on.

An ldproxy server puts links to `http://localhost:7080` in its answers, the external URL of its Docker Compose setup. The agent `inspect` fetches on the host and can follow them; Claude Code fetches from its sandbox, where that address does not reach the host. The groundwater image is private: log in to `ghcr.io` with a token with package access.

The opt-in live contract smoke test `AIRCO_GROUNDWATER_MCP_LIVE=1 uv run pytest -q tests/test_groundwater_mcp_live.py` (in PowerShell, set `$env:AIRCO_GROUNDWATER_MCP_LIVE = "1"` first) needs the groundwater server running. It checks its version, queries BRO for tube 1 of `GMW000000024250`, checks response caps and a plot covering more than 90 days, and runs the agent `inspect` against the server.

The groundwater server names tools like `groundwater-monitoring.tubes.search`; the model APIs accept no dot, so the agent `inspect` sees `groundwater-monitoring_tubes_search`, while the server instructions retain the original names.

The updated server sends the same JSON in MCP `content` and `structuredContent`; Inspect uses the text content. `series.get` takes `gldBroId` and returns at most 500 observations, while `series.daily` takes `wellBroId` and `tubeNumber` and returns at most 90 days. Both accept inclusive `from` and `to` ISO dates in Europe/Amsterdam and report `window.total`, `returned`, and `truncated`: use explicit periods and split them if truncated. Without dates, `get` uses the last 90 days up to the dossier's latest measurement; `daily` uses the last 90 days up to the tube's latest research date. `series.plot` takes a tube and the same period arguments, defaults to 365 days, and is not subject to the 90-day daily response cap. Malformed or reversed dates return `INVALID_PERIOD`; more than 200,000 readings in a requested period can return `LIMIT_EXCEEDED`, so narrow it. `series.assess` reads the years it needs independently.

The server's `series.daily` chooses an eligible reading closest to noon by its priority rule; it does **not** calculate a daily mean. The `dsfl-06` and `dsfl-08` questions ask for means of provisional readings, so an agent must use bounded `series.get` calls for the appropriate GLD, check truncation, and calculate the mean itself. Missing days remain gaps. Server-side full-range access and moving `unit` and `referencePlane` to the series level remain open.

`--ids` or `--tags` choose other samples than a variant's default, also for a variant with an MCP server. In `dsfl`, `--tags groundwater` selects the three groundwater questions; `--tags bag,groundwater` selects the original eight questions without the subsurface drafts. `--tags subsurface` selects the eight subsurface questions; `dsfl-16` is the one a variant serves, with `--tags bgt`. `--tags bro` includes both groundwater and subsurface questions, on every variant.

Claude Code sends a system prompt of tens of thousands of tokens per call, so a run costs more than with the agent `model`, and `message_limit` counts two messages per tool call. The defaults of 60 messages, 600,000 tokens, 900 seconds and $2 are a starting point; the report shows which limits a measurement hit. The cost limit was $0.50 until a map question in the dsfl test set stopped every Opus run before it showed the map: reading the BAG costs 200,000 to 400,000 tokens.

## Run the matrix

The matrix runs a test set across variants, models and epochs with one agent, as one Inspect `eval_set`, and produces a log bundle. A matrix against paid models costs money, so run one only after the project lead approves it. During development, run Claude Haiku 5.5 and Mistral Small 4 only; the working group settles the models per measurement.

1. Show the number of runs and the maximum cost.

	```bash
	uv run airco-matrix --models anthropic/claude-haiku-5-5,mistral/mistral-small-2603 --epochs 3
	```

	With paid models, the command stops after these lines; add `--plan` to stop after these lines without the last, whatever the models, with exit code 0:

	```text
	variant 0: 1 samples x 2 agent-model pairs x 3 epochs = 6 runs
	6 runs (1 variants, 1 agents, 2 models)
	at most 6 x 0.50 = 3.00 dollars for paid models
	paid models anthropic/claude-haiku-5-5, mistral/mistral-small-2603: rerun with --yes to start
	```

	The matrix runs the test set `imgeo` unless you add `--testset <name>`. `--agents model,inspect,claude-code` runs all agents in one matrix, so that one bundle holds the whole measurement; `--variants`, `--ids`, `--tags`, `--cost-limit`, `--token-limit`, `--message-limit` and `--time-limit` narrow it down; `--help` lists all options.

2. Commit first, so that the log records a commit that holds everything the run used. Then start the matrix with the same command plus `--yes`. The matrix is named after its start time, such as `2026-10-19T21-06-14`, so that bundles sort by time; `--name` overrides that. The logs go to `logs/<name>/` and the log bundle to `reports/<name>/logs/`.

An `eval_set` resumes an interrupted matrix: run the same command again with `--name` set to the name of the interrupted one, and it skips the runs that finished. A matrix with other models, variants or samples needs its own name, because Inspect refuses a log folder with different task parameters (`PrerequisiteError`).

For a single task, use Inspect directly. Every task parameter is a `-T` option:

```bash
uv run inspect eval airco_harness/airco -T agent=claude-code -T ids=imgeo-G04-03 --model <model>
```

## Make the report and publish

```bash
uv run airco-report logs/<name> --out reports/<name>
uv run airco-logcheck reports/<name>
```

With `--out`, the report goes next to the bundle: `reports/<name>/report.md`, and `reports/<name>/runs.csv` with one line per run. Without `--out`, it goes to `logs/<name>/report/`, outside git. With an `ANTHROPIC_API_KEY`, it also writes `tool-tokens.json`: per tool set of a Claude model in the logs, the tokens of its tool definitions, counted with Anthropic's free `count_tokens` as the request with the tools minus the request without them, including the text the provider adds for tools. The provider reports a call's input only as a whole, so the site takes the tool definitions of each call from this file, and estimates them from their length where it has no count, marked with ≈; such an estimate can be far off, because a provider's own tool, such as its web search, costs thousands of tokens in a few characters. Commit the file with the report.

The report averages each sample over its epochs first, then takes the mean and standard error over samples. A run that hit a limit counts with the scores it got, 0 where it got none, because the agent did not answer. A run that ended in an error is left out of the averages, because the harness failed. Both kinds are listed under "Runs with an error or at a limit" with their reason.

`runs.csv` has these columns, in this order:

| Column | Content |
| --- | --- |
| `model`, `variant`, `sample`, `epoch` | The run |
| `task`, `defect` | From the sample |
| `failed`, `limit`, `reason` | `failed` is `True` for a run with an error; `limit` names the limit a run hit; `reason` holds either |
| `tool_calls` | Tool uses in the conversation, as the `source` scorer counted them: the agent's own tool calls and the tools the model's provider ran on its servers, such as a web search |
| `skills`, `skill_used` | The skills the run loaded with a skill tool, joined with `, `; `skill_used` is 1 when it loaded one, 0 when its variant offered a skill and it loaded none, empty when the variant offered none |
| `format_tool_calls` | For a sample that asks for the format after the question, the tool uses in the turn that asks for it; empty for other samples |
| `tokens`, `tokens_input`, `tokens_output`, `tokens_cache_read`, `tokens_cache_write`, `tokens_reasoning` | Token counts |
| `total_time_s`, `working_time_s` | Time in seconds, the second without waiting for a provider limit |
| `cost` | Dollars, priced per model call from `model-costs.yaml` in this checkout, by the prompt length of that call, plus web searches; not Inspect's logged `total_cost`, which uses the highest price; empty for a model without a price |
| `retrieved` | The URLs the agent retrieved with success, each with its class for `source`, joined with `; ` |
| `hosts` | The hosts of those URLs, each once with its class, joined with `, ` |
| `rule` | The scoring rule of the sample, such as `fields` or `map` |
| `explanation` | What the rule found, such as the wrong fields or how many required panden the map shows |
| `mcp_server` | The MCP servers the run met, each as `<name> <version>`, separated by commas; empty for a run without one |
| `correct`, `complete`, `invented`, `parseable`, `source` | The quality metrics |

`airco-logcheck` searches the logs for keys, e-mail addresses and home directories. If it finds something, it exits with code 1: publish nothing and find the cause. An email address that an agent read on a web page, such as the contact address of a sports club, is not a leak of ours but still personal data, and so is the user name in a home directory that a traceback names: `airco-logcheck --mask reports/<name>` replaces each address with `[email removed]` and each home directory with `~` in the logs, prints where it found the home directories, and then scans again. The scores do not change; `airco-rescore` confirms that. Then commit `reports/<name>/`. Keep `logs/` out of git; the bundle holds the same `.eval` files, and `.gitignore` leaves out the viewer files of the bundle.

**GitHub Pages.** Every push to `main` runs `.github/workflows/pages.yml`, which runs `airco-logcheck` again, builds the site with `airco-pages` and deploys it. The site is a dashboard over all committed measurements, read from their logs, so a measurement made before a column existed still takes part:

| Page | What it shows |
| --- | --- |
| Measurements | Every measurement, and per test set the newest run of each sample as a heatmap of models by agents |
| Measurement | One measurement: its main finding in a few sentences; `correct` (the default) or `complete` per model and agent with the gain of each variant over variant 0, on the questions both ran; the questions that fail; the cost per correct answer; and per question every run as a mark and as a row of its runs table. When a variant offered a skill, the table of trajectory and cost adds Skill used, the share of runs that loaded one. A mark or a row opens the run below the row: its outcome, scores, sources, the skills it loaded when its variant offered one, a link into the Inspect viewer, its model calls (its tokens per kind as one bar, with the tool definitions hatched, counted exactly where the report has tool-tokens.json and estimated from their length elsewhere; then one row per call with its tokens as a bar, its price and the tools it called, each labelled as an MCP server's, a skill, the harness's or the agent's own; a row opens what the call read for the first time, what the model wrote, and a link to that call in the viewer; `#run=…&call=n` links to one), and for a map question its map on the BRT achtergrondkaart of PDOK in RD (EPSG:28992), where a click on a place shows a table of what the agent said about it. The Metric selector switches the finding, the per model and agent chart and the questions that fail between `correct` and `complete`, and is kept as `#metric=` in the URL; `#run=` opens a run directly |
| Compare | Measurements over time, variants, models or agents side by side, with the rest held fixed |

The pages compute their numbers the way `airco-report` does: per sample over its epochs, then the mean and standard error over the samples; `tests/test_site_stats.py` holds the two to the same result. The comparison scores every group in a row on the samples all groups in that row have, so a difference is never a difference in questions, and it warns when the groups differ in test set version, commit or limits. It also warns when the runs of the groups met different MCP server versions, except when it compares variants, which differ in their server by design. Measurements of different samples have nothing to compare: comparing over time needs the same sample in more than one measurement. The map draws with Leaflet and Proj4Leaflet; NL Maps (nlmaps.nl) offers the BRT only in Web Mercator. To look at it before you push:

```bash
uv run airco-pages && python3 -m http.server -d site
```

The site is built from git and is not committed; `.gitignore` lists `site/`. It reads the expected outcome and the BAG extract of a map question with `git show` at the commit in the run's log, so the build needs the full history: the workflow checks out with `fetch-depth: 0`, and a shallow clone fails with the commit it lacks. The repository needs GitHub Pages switched on once, with "GitHub Actions" as the source, under Settings, Pages.

Reading a measurement's logs and bundling its viewer take most of the build. With `--cache <folder>`, `airco-pages` keeps each measurement's part under a key of its logs and of the code, test sets, sources, reference models, prices and lock file it is read with, and reuses the part while none of these changed. A change to the pages' scripts in `src/airco_harness/site/` alone therefore rebuilds no measurement; a change to the harness rebuilds them all. The workflow keeps that folder between builds with `actions/cache`. Without `--cache` every build reads every log.

## Run a measurement from GitHub Actions

`.github/workflows/measure.yml` runs the matrix on a runner instead of your machine. It has four steps:

1. **Plan.** The job `plan` runs `airco-matrix --plan` with the inputs, names the measurement after the start time and writes the inputs, the number of runs and the maximum cost to the run summary. It has no secrets, and an argument the matrix rejects fails it here.
2. **Approval.** The job `measure` uses the environment `measurement`. It waits until a required reviewer approves, and only then does GitHub release the secrets. Read the plan in the summary before you approve.
3. **Measure.** The job runs the matrix, then `airco-logcheck --mask`, and uploads `logs/<name>` and `reports/<name>` as the artifact `measurement-<name>` for seven days. Artifacts and job logs of a public repository are visible to any GitHub user, so nothing is uploaded before the check passes. If part of the matrix failed, its logs are still uploaded and the job stays red.
4. **Publish.** With the input `publish`, the job `publish` makes the report, checks it again and opens a pull request that adds `reports/<name>/`. When you merge it, `pages.yml` publishes the site.

Dispatch it from the Actions tab (Run a measurement, Run workflow) or from the command line:

```bash
gh workflow run measure.yml -f sonnet=false -f opus=false -f mistral_medium=false -f mistral_large=false -f kadaster_qwen=false -f agent_claude_code=false -f epochs=1
```

To compare the MIM skills on the test set `mim`:

```bash
gh workflow run measure.yml -f testset=mim -f variants=0,skill-mim,skill-mim-kennis,skill-mim-combi,skill-mim-kennis-original,skill-mim-combi-original -f agent_model=false
```

The form has a checkbox per agent and per model the working group uses, all checked, so a plain dispatch runs the full matrix; the plan in the run summary shows its size and maximum cost before you approve. Uncheck what you do not need, and add models outside the list in `other_models`. `variants` maps to `--variants` for the matrix and for `airco-servers`, `0` by default; its description lists every variant, and two join with `+` as on the command line. A `--variants` in `options` comes later and wins. `epochs` maps to `--epochs`; put any other `airco-matrix` option in `options`, such as `--ids dsfl-01 --cost-limit 1` for a quick check. `runner` chooses `github` or `kadaster`, and `publish` is off by default.

**One-time settings.** Under Settings, Environments, create `measurement`. Add required reviewers, limit deployment branches to `main`, and add the secrets `ANTHROPIC_API_KEY`, `MISTRAL_API_KEY`, `OPENAI_API_KEY`, `GOOGLE_API_KEY` and `KADASTER_API_KEY`. Leave out the ones you do not use. For a variant with an MCP server from a private image, add the secret `GHCR_TOKEN` (a token with `read:packages` that has access to the package) and the environment variable `GHCR_USERNAME` (the GitHub user of that token); the job logs in to GHCR before the matrix and logs out at the end. Before the matrix the job runs `airco-servers up` with the `options`, which starts the servers on the host that the variants in `--variants` need and no others; after the matrix `airco-servers down` stops them. After the matrix it makes the report with the Anthropic key, so that `tool-tokens.json` holds the exact counts of the tool definitions; the publish job keeps that file. Add `KADASTER_BASE_URL` as a repository variable under Settings, Secrets and variables, Actions, not in the environment, because the job `plan` has no environment and must skip the same models as `measure`. For `publish`, switch on "Allow GitHub Actions to create and approve pull requests" under Settings, Actions, General.

**Kadaster models.** Only `runner=kadaster` passes `KADASTER_BASE_URL` to the matrix. On `runner=github`, the matrix skips the `openai-api/kadaster/...` models, and the plan shows which ones.

**Self-hosted runner.** With `runner=kadaster`, the job runs on a runner with the label `kadaster-airco`. The machine runs Linux with Docker, which the agent `claude-code` needs, and needs outbound HTTPS only. Register the runner as ephemeral, so that every job starts with a clean workspace. The workflow accepts `workflow_dispatch` only: the repository is public, and a pull request or a fork must never be able to start code on a machine inside Kadaster. A job on a runner also waits for the approval above.

## Rescore and repeat runs

An independent assessor can check runs from the log without help from the builder. Rescoring needs no API keys; repeating runs needs keys for the models you repeat.

Set up a clean checkout and check it:

```bash
git clone https://github.com/Geonovum-labs/airco-harness.git && cd airco-harness
uv sync --all-extras && uv run airco-sources --check && uv run pytest -q
```

**Rescore.** A log bundle is in `reports/<name>/logs/`, with the logs in `logs/logs/*.eval`.

```bash
uv run airco-rescore reports/<name>/logs/logs/*.eval --out rescore
```

For each log, the command prints how many scores equal the original, followed by every difference as `(sample, epoch, scorer, key): old -> new`. If a score differs by more than `--tolerance` (default 0), it exits with code 1. To judge the runs without knowing the original scores, look at them in the viewer first.

A warning on stderr means that your checkout is not at the commit of the run, or that the run or your checkout has uncommitted changes. The test set, the reference model, the scorers and the sources are all in git, so a score difference can then come from such a change. The commit of the run is in the log under `eval.revision`. Copy the logs outside the repo, check out that commit, and rescore the copies.

**View a run.** `uv run inspect view --log-dir reports/<name>/logs/logs` opens a viewer at `http://127.0.0.1:7575`. For each run it shows the question, every model call, every tool call with its result, and the scores with their explanation. The Info tab shows the model, the commit and the task metadata.

**Repeat.** Models are not deterministic, and the web changes, so a new run does not have to match the original. It must use the same agent, the same test set and the same limits; the log names them in `eval.metadata` and `eval.task_args`.

```bash
uv run airco-matrix --models <model> --agents <agent> --ids <sample-id> --epochs 1 --name repeat
uv run airco-report logs/repeat
```

The working group settles the margin within which a new run counts as close enough.
