# Python Flow CLI

Python Flow validates and synchronizes PolyAPI resources from local Python
functions and JSON artefacts. It also provides OpenAPI training with AI metadata
enrichment, scoped resource cleanup, function logs, and schema refresh.

Check the installed Flow version with `flow --version` (or `flow -V`) when
using the configured shell helper. From the project root, you can also run:

```bash
uv run --locked python cli/flow.py --version
```

Before dependency setup, `python3 cli/flow.py --version` works with just Python.
Flow's versioned baseline was **1.1.0**; **1.2.0** adds self-update, **1.3.0**
adds MCP server deployment, **1.4.0** adds agent skills, and **1.5.0** adds
PolyAPI Release 35 support: second-level job intervals and `jobs run`, direct
webhook-to-server-function connections, in-place subscription updates, Twilio
token and widget references, server-function background runs and container
concurrency, and Canopy public access. **1.5.1** rejects a local trigger
sourced from a webhook bound to a server function, because the binding
replaces that webhook's triggers. **1.6.0** adds
[table data](#table-data). **1.7.0** makes `skills add` and `skills update`
list the installed skills that the root `AGENTS.md` does not mention. **1.7.1**
moves the tests of the repository's own workflows out of `cli/tests/`, so an
update no longer replaces them; see
[workflow tests](../docs/UPGRADING_FLOW.md#workflow-tests-live-outside-cli).
**1.7.2** builds a function that imports a name the generated bindings do not
have yet, for example a new table, in the same way as on a fresh clone.
**1.7.3** makes Flow's own tests ignore the SDK bindings that the project
generated, so `flow self-update` can complete in a project that has them.
**1.8.0** adds `cache_poly_library` to server-function
[settings](#server-function-settings).
Its version is maintained in `cli/__init__.py`, independently of the workspace and PolyAPI SDK.
Patch releases contain fixes, minor releases add compatible features, and
major releases introduce breaking changes. Matching language versions do not
imply identical features; each CLI's version advances with its own releases.

Preview and apply updates with `flow self-update --check` and
`flow self-update`. See [Upgrading Flow](../docs/UPGRADING_FLOW.md) for
compatibility checks, customization review, and recovery.

See [setup and development](../docs/SETUP.md) for Python 3.12.12 setup,
dependencies, and environment configuration. The
[template homepage](../README.md#learn-by-example) links to the sample workflows.

Run from the repository root:

```bash
ENVPATH=workflows/dev.env uv run --locked python cli/flow.py push --dry-run
ENVPATH=workflows/dev.env uv run --locked python cli/flow.py push --paths sample_workflow --types functions,variables,webhooks,triggers,jobs
```

Run utility commands with `uv run --locked python -m cli.operations --help`.

`--paths` accepts comma-separated repository paths or shortcuts below
`workflows/src/`. `--types` accepts the resource types below, plus
`client-functions` and `server-functions` as narrower function selectors.

| Type | Source | Synchronization |
| --- | --- | --- |
| `functions` | `client/*.py`, `server/*.py` | Create/update Python functions from inline `polyConfig` |
| `variables` | `artefacts/vari/**/*.json`, `*.jsonc` | Create/update Vari; existing secret values protected by default |
| `tables` | `artefacts/tabi/*.json` | Synchronize Tabi definitions |
| `table-data` | `artefacts/tabi/data/*.json` and `data/<environment>/*.json` | Insert and update Tabi rows by key; see [table data](#table-data) |
| `schemas` | `artefacts/schemas/*.json`, `*.jsonc` | Create/update named schemas |
| `webhooks` | `artefacts/webhooks/*.json` | Create/update endpoints, security references, and direct server-function connections |
| `triggers` | `artefacts/triggers/*.json` | Resolve webhook and server references; recreate structural changes |
| `jobs` | `artefacts/jobs/*.json` | Resolve server functions and synchronize schedules |
| `ai-functions` | `artefacts/ai-functions/*.json`, `*.jsonc` | Create and patch AI functions |
| `mcp-servers` | `artefacts/mcp-servers/*.json`, `*.jsonc` | Create and patch MCP servers by exact name; never orphans |
| `canopy` | `artefacts/canopy/*.json`, `*.jsonc` | Create applications and update configuration/description |
| `subscriptions` | `artefacts/subscriptions/*.json`, `*.jsonc` | Create GraphQL streams; update settings in place; structural changes require confirmed recreation |

Both `artefacts/` and legacy `artifacts/` spellings are discovered.

The push order is Vari → Canopy → Tabi → table data → schemas → Python functions →
AI functions → MCP servers → webhooks → triggers → jobs → subscriptions. Regular `push`
synchronizes client functions before server functions; `push-dynamic` uses
the dependency graph to order its planned functions. Pushes selecting Python or AI functions
regenerate the SDK even when remote functions are unchanged, unless `--skip-generate`
is supplied or generation is disabled in configuration. Dry runs do not generate.
A failed generation is retried by the next push, including `--resume`.

## Interactive setup

For a new project, the root README's [kickstart command](../README.md#getting-started)
handles cloning, dependencies, skills, namespaces, SDK generation, and editor
configuration. It reuses the same identity verification, environment pin, and
target/editor save path described here. The following manual setup remains
available for existing checkouts and target changes.

Load the [Bash/zsh, Fish, or PowerShell helper](../docs/SETUP.md#existing-checkout-or-manual-setup)
once, then run `flow setup`. The shell function activates the project's `.venv`
and forwards resource commands to `uv run --locked python cli/flow.py`, with
the selected `ENVPATH`. It finds the nearest Python Flow project from the current
directory; it does not bind future commands to the checkout where the profile
was installed.
Version and self-update commands bypass environment selection; self-update
uses the existing interpreter without syncing or installing dependencies.

Setup uses the pinned Python SDK's native interactive setup and generation.
It removes inherited `POLY_API_KEY` and `POLY_API_BASE_URL` only in its child
process so the SDK does not bypass its prompts or reuse exported credentials.
The SDK's saved values remain the defaults. Credentials are never placed in
shell aliases, arguments, editor settings, or the non-secret selection state.

`GET /whoami` must return an authenticated environment ID and tenant/environment
names before project configuration is written. Redirects and failed identity
requests stop setup. A production name suggests prod; unclear or mixed names
suggest dev. Both file choices remain available, and the selected tenant and
environment are shown at confirmation. Previous selection wins only for the
same base URL and environment ID.

Setup saves `TARGET_ENV_ID` in the selected env file. New files use saved SDK
setup without duplicating the URL or key. Existing explicit connection bindings
(including aliases) are updated to the confirmed target. A new target gets an
empty `POLY_EXEC_API_KEY` to prevent an inherited execution key being used;
an existing file's target change requires
explicit confirmation and clears that key too. Other workflow configuration is
preserved. Existing env files must be untracked and Git-ignored. Setup does not
rename contexts, train APIs, deploy resources, or weaken branch/OTP safeguards.
Its yes/no prompts show `[y/N]`, like every Flow prompt: Enter answers no, so
type `y` to create or save the selected env file.
Native SDK configuration/generation occurs first and is not rolled back when a
later prompt is cancelled.

Editor settings live in ignored `.vscode/settings.json`; selection metadata
lives in ignored `.flow/setup.json`. Bash uses `.bash_profile` on macOS and
`.bashrc` elsewhere, Fish uses its `conf.d/poly_flow.fish`, and PowerShell uses
`$PROFILE.CurrentUserAllHosts`. Profile registration is optional, shown before
writing, and not duplicated on later runs. An existing command named `flow` is
preserved; inspect or remove it yourself before loading this implementation.
Remove the marked loader entry to uninstall it from future terminals.

For use without shell integration:

```bash
uv run --locked python cli/flow.py setup
```

That command configures the SDK, env file, and editor but cannot activate the
calling shell or define a shell function. The implementation is kept in
`cli/setup.py` plus three thin `cli/shell/flow.*` loaders. Reusing it in another
project currently requires the same Flow entrypoint, locked uv project,
`.venv`, env example, and ignore rules; it is not a globally installed package
or GitHub app. It adds no runtime dependency.

## Agent skills

Install and refresh the [poly-skills](https://github.com/polyapi/poly-skills)
guidance that coding agents load from `.agents/skills/`:

```bash
flow skills add
flow skills add python
flow skills update
flow skills update --dry-run
```

Without the shell helper, run the same commands with
`uv run --locked python cli/flow.py skills ...` or `make skills ARGS="update"`.
The shell helper requires `flow setup` first, like its other commands; the
direct forms do not.

Without a setup name, `add` asks what the skills are needed for. Each setup
installs every skill in its poly-skills packs:

| Setup | Prompt answer | Packs |
| --- | --- | --- |
| `python` | Coding in Python (default here) | `general`, `polyapi-common`, `polyapi-python` |
| `typescript` | Coding in TypeScript | `general`, `polyapi-common`, `polyapi-typescript` |

Each skill folder is copied to `.agents/skills/<skill>/` under its own name.
The Python and TypeScript packs use the same skill names, so Flow refuses to
combine those two setups in one project. Flow records the selected setups, the
poly-skills commit, and a content digest for each installed skill in
`.agents/flow-skills.json`. Commit that file with `.agents/skills/` so
collaborators share the same skills. The TypeScript Flow CLI uses the same
setups and record format.

`update` refreshes the recorded setups from poly-skills `main` and installs
skills that have since been added to their packs. It compares each folder with
the digest recorded when Flow installed it:

- Unmodified folders are refreshed.
- Folders with local edits are kept while poly-skills has no newer version.
- A folder with local edits that poly-skills has since changed, or a same-named
  folder that Flow did not install, is marked `!`. Flow asks before replacing
  it; answering no keeps it and updates the rest. Without an interactive
  terminal, such folders are kept unless `--yes` is supplied.
- Skills that are no longer part of a setup are reported and left in place.
- Skill folders with other names, such as your own skills, are not changed.

To reinstall a skill, delete its folder and run `update`. CRLF line endings and
file browser metadata such as `.DS_Store` do not count as local edits.
`--dry-run` prints the plan without changing files.

Every `add` and `update`, including a dry run, ends by listing the skills of
the recorded setups that the root `AGENTS.md` does not mention, each as a line
to paste into that file. A skill counts as mentioned when the file names its
folder, `.agents/skills/<skill>`, so naming a folder anywhere in the file also
silences the entry for a skill you chose not to use. Flow only reads
`AGENTS.md` and never changes it. Without a root `AGENTS.md`, Flow says the
check was skipped.

Kickstart runs `flow skills add python --yes` on the poly-skills archive it
has already downloaded and checked, which replaces the template's bundled skill
copies with the poly-skills versions. In an existing checkout,
`flow skills add python` marks the bundled copies `!` because they are reviewed
template copies that Flow did not install; keep or replace each set as needed.

Skills are downloaded over HTTPS as the public poly-skills archive, so Flow
needs neither Git nor GitHub sign-in. `--ref` selects a branch, tag, or commit.
`--source` selects another public GitHub repository
(`https://github.com/owner/repository`), a private one through Git over SSH
(`git@github.com:owner/repository.git`), a local Git checkout (committed files
only), or a `.tar.gz` archive downloaded from GitHub. Both options apply to
that run only; the lock records a source only when it is another GitHub
repository. Links, protected
files such as `.env` files or keys, and unsupported entries stop the command
before files change. Skills commands use no environment file, PolyAPI
connection, or target verification.

## Dependency-aware deployments

Use `push-dynamic` when updating shared client functions. It uses Python's AST
to find generated SDK references, then deploys changed functions, intermediate
client functions, and their consuming server functions in dependency order.
A client function is embedded in its consumers' generated SDK; an unchanged
server source therefore still needs rebuilding after its client code changes.
Traversal stops at server functions because subsequent server calls run over HTTP.

```bash
# Compare selected local functions with the selected instance and preview consumers.
ENVPATH=workflows/dev.env uv run --locked python cli/flow.py push-dynamic --dry-run
ENVPATH=workflows/dev.env uv run --locked python cli/flow.py push-dynamic --paths sample_workflow --dry-run

# Force one named function and its consumers, including unchanged functions.
ENVPATH=workflows/dev.env uv run --locked python cli/flow.py push-dynamic example.utilities.log --dry-run
ENVPATH=workflows/dev.env uv run --locked python cli/flow.py push-dynamic example.utilities.log

# Resume an interrupted dependency deployment against the same target.
ENVPATH=workflows/dev.env uv run --locked python cli/flow.py push-dynamic --resume
```

- `--paths` and `--types client-functions` / `server-functions` select where
  changes are detected. Consumers can be outside that selection; the plan lists
  those additional functions before any resource writes.
- Positional seeds and comma-separated `--seeds` accept exact `context.name`,
  source files, or directories. Named seeds default to functions only when
  comparison is omitted or `--seed-from none` is selected. Explicit `remote` or
  `specs` comparison retains the configured resource set in live runs. Use
  `--types` to choose resources and `--paths` to scope detection and resource
  synchronization. Interactive runs selecting other resources offer the normal
  scope prompt. The effective resource selection, including
  `POLY_DEPLOY_ENABLED_TYPES`, must include functions; an invalid selection stops
  before resource writes or resume-state changes. Offline reports remain
  functions-only. Named or scoped runs do not inspect or delete orphans.
- By default, changes are compared using native Python SDK payloads, including
  source, metadata, requirements, and generated contexts. A changed intermediate
  client becomes a seed so its other consumers are included too.
- Server payloads include contexts and third-party package requirements from
  reachable Python client functions, including nested clients and accessible
  tenant/public clients. Live discovery reads the selected target's `/specs`
  catalog using its SDK visibility, namespace, language, and precedence rules,
  including generated `_async` wrappers for server, API, AI, and auth functions
  (`introspectToken`, `refreshToken`, and `revokeToken`; `getToken` has no alias);
  the key needs library-generation access. Local source takes precedence for
  the same declared function. A live plan rejects local declarations whose SDK
  names, including server `_async` aliases, are exported by a different function;
  rename the conflicting function before deploying. Shared clients supply
  dependencies only and are never deployed or added to orphan ownership. Missing
  source for a referenced Python client stops the plan. Offline reports cannot
  inspect these shared clients.
  Transitive client requirements are collected from import statements, including
  function-local imports, without executing client source or importing its
  modules. Resolution uses the pinned Python SDK's package-name mapping and
  base-image exclusions; requirements are deduplicated. Required packages must
  have installed distribution metadata in the local environment. Traversal stops
  at HTTP wrappers, auth helpers, and webhook listeners. Local deployable schema
  extraction still uses the SDK's full parser, which executes local module-level code.
  Referenced root-level functions such as `poly.helper()`, Vari such as
  `vari.root_setting.get_async()`, and Tabi such as
  `tabi.root_table.select_many({})` require unfiltered SDK
  generation because the platform's context filter cannot select an empty root
  context. Flow clears the server's generation filter and retains transitive
  client package requirements. Root Vari references are retained from both server
  source and nested local or shared clients, including reads, updates, injection,
  and `onUpdate` listeners. Vari and Tabi aliases respect Python lexical scopes,
  fixed tuple positions, and resource values passed to same-file helpers, so
  separate helpers can reuse a local name without losing dependencies.
  Flow also matches returned resource values against the live SDK catalog and
  table query/row types against native SDK exports, without executing those definitions. An `errorSchema` also needs an `outputSchema`, a required `status`
property fixed to `"failed"`, and a required string `message` property.
  Direct scoped resource values retain their owning contexts before newly
  synchronized resources appear in that catalog.
  Table-rendering failures are checked against each server's effective generation
  scope and referenced exports. Unsupported tables outside that scope do not block
  deployment; required tables and tables included by unfiltered generation still do.
  When Tabi is synchronized in the same run, Flow rechecks the updated catalog
  against the prepared server scopes before writing any functions.
  Catalog-backed module imports and aliases narrow to their referenced children;
  excluded sibling resources do not become dependencies just because they share a
  parent module. A visible root Tabi or Vari with the same name as that module does not
  override a narrowed child reference. An explicit child generation scope can
  also satisfy an unused module import or alias when it survives context exclusions.
  Actual root-resource values, methods, and table types still require unfiltered generation
  and retain its scope guards.
  Actual table/type values and namespaces passed to unknown code remain dependencies.
  Scoped table exports keep their owning contexts. Root HTTP wrappers and webhook listeners retain
  the same generation requirement without loading their implementation. Webhook
  listeners use their declared name, such as `poly.events(callback)`, with no
  `_async` alias. Explicit `generate_contexts` or context exclusions make this
  combination invalid; Flow stops before
  deploying the affected server.
- Every planned function must pass SDK parsing, payload validation, namespace
  ownership, and exclusion checks. An excluded consumer blocks the plan rather
  than leaving it stale. `--skip-invalid` is unsupported for dependency plans.
- Identical intermediate clients are redeployed by default.
  `--skip-unchanged-cfx` skips those clients after comparison; affected servers
  are still rebuilt. Offline `--seed-from none` cannot compare clients, so it
  retains intermediates and prints a warning even with `--skip-unchanged-cfx`.
  `--force` also bypasses the existing timestamp guard;
  an unchanged consumer rebuild does not require bypassing that guard.
- Live runs ask for confirmation after printing the plan. Above `--max-leaves`
  (default 10), also type the server count. `--yes` (or `-y`) accepts this plan prompt
  non-interactively; production, execution-key, environment, and OTP checks
  still apply. The existing `--skip-validation` acknowledgement also covers
  this confirmation prompt.
- Failed or blocked prerequisite resource sync prevents function deployment.
  A failed function deployment stops the remaining pipeline. Pending function identities
  stay in target-bound resume state, so `--resume` rebuilds unfinished consumers
  even if their source and the already-deployed clients now match the platform.
  A subsequent run cannot silently discard an unfinished tree. Dry runs do not
  write or clear that state. Deployments are sequential, not atomic.

Python import aliases, chained aliases, `global`/`nonlocal` bindings, tuple
assignment (including starred unpacking), `typing.cast`, function references,
and namespace arguments forwarded to same-file helpers are recognized. Unpacking
resolves fixed positions; starred captures and uncertain expanded values retain
conservative SDK references. Helper calls track fixed positional arguments before
the first `*args` expansion and named keyword arguments; positional arguments
after an expansion retain conservative references. Function, Tabi, and Vari
arguments and defaults remain SDK dependencies even when the helper ignores them.
Unused function imports and aliases also retain the exports Python evaluates.
Namespaces still narrow to the referenced children, without including siblings.
Server SDK `_async` wrappers resolve to their server identity; client functions
retain their declared names, including a literal
`_async` suffix, when resolving dependencies and transitive SDK generation contexts.
Callable attributes such as `poly.example.helper.__call__()` resolve to the longest
known function prefix, so their consumers rebuild and inherit client requirements.
Exact identities take precedence; matching remains case-sensitive.
Shared consumers are deployed once. Cycles have a stable internal order, followed
by their downstream consumers. Namespace values or dynamic `getattr` access
include all matching local functions conservatively and appear as a warning.
Class-held SDK namespaces and namespace arguments captured by `**kwargs` receive
the same conservative treatment because instance attributes and keyword mappings
can escape lexical alias tracking.

The graph covers local deployable functions. It cannot discover consumers in
other repositories or references constructed entirely at runtime with `eval`,
`exec`, or dynamic module imports. Wildcard SDK imports are rejected. Use explicit
generated SDK calls for dependency tracking. Live payload comparison is the
default; cached-code comparison is an explicit option described below.

### Comparison and graph reports

| Option | Behavior |
| --- | --- |
| `--seed-from remote` | Detect changes using live native SDK payload comparison, including metadata. Default when no named seeds are supplied, or when `--paths` is supplied. |
| `--seed-from specs` | Detect code changes using the native Python SDK's `polyapi/poly/specs.json` cache, applying its client-language filter and callable-export precedence, including root entries and generated `_async` wrappers. Wrappers are not separate function identities. Explicit seeds are still included. |
| `--seed-from none` | Start only from forced seeds. Live runs still compare affected clients and promote changed intermediates. |
| `--json` | Write one structured report to stdout, with progress on stderr. Implies `--dry-run`, even with `--yes` or `--force`. Cannot be combined with `--build-schema`. Includes seeds, deployment order, cycles, nodes, and final status; excludes payloads and credentials. |
| `--why context.name` | Show paths from seeds to that function, then exit without deploying. Reports at most 25 paths and indicates truncation. |
| `--hubs` | List local client functions ranked by affected server count and transitive client caller count, then exit offline. |
| `--through-sfx` | Expand reporting through server HTTP calls. Additional callers are marked as report-only and are never added to the deployment order. |

Named seeds disable initial automatic detection unless `--paths` or an explicit
`--seed-from remote` / `specs` is supplied. Source files and directories are also
accepted as seeds. A cache comparison checks code only, so use live comparison
for metadata-only changes. Missing cached functions or missing implementation
code conservatively count as changed. Missing code is common with filtered caches
and server specifications. A missing or invalid cache stops the command. Comparison
preserves whitespace within source lines, including multiline strings.

The SDK cache does not establish the target environment; reports label its
environment as unknown. Live runs using cached seeds still load the selected
target, check ownership and timestamps, parse native deployment payloads,
resolve remote client dependencies, and apply the normal confirmation and
production safeguards. Use a live `--seed-from remote --dry-run` to verify the
actual target before deploying.

`--dry-run` (including the dry run implied by `--json`) with an explicit
`--seed-from specs` or `none` is an offline, functions-only graph preview.
`--why` with either of those modes is also offline.
These modes and `--hubs` do not load an environment file, request credentials,
parse deployment payloads, refresh schemas, or modify resume state. Supply the
non-secret namespace (and any discovery/exclusion settings) in the process
environment. They cannot verify target state or remote-only dependencies.
`--why`, `--hubs`, and offline previews reject schema refresh, orphan deletion,
and resume flags. Live JSON previews use the normal dry-run pipeline for selected
resources; they never deploy, generate the SDK, or change resume state. Schema
refresh is also rejected with `--json`. Without an explicit offline mode, `--why`
and `--json` read the verified live target.

```bash
# Offline: inspect shared clients without credentials or an environment file.
POLYAPI_NAMESPACE=example uv run --locked python cli/flow.py push-dynamic --hubs --json

# Offline: compare with the last native SDK cache and include HTTP callers in the report.
POLYAPI_NAMESPACE=example uv run --locked python cli/flow.py push-dynamic --seed-from specs --through-sfx --json

# Offline: explain one forced client's path to a server.
POLYAPI_NAMESPACE=example uv run --locked python cli/flow.py push-dynamic example.utilities.log --seed-from none --why example.sample_workflow.motd_server

# Live read: validate the plan against the selected instance.
ENVPATH=workflows/dev.env uv run --locked python cli/flow.py push-dynamic --seed-from remote --json
```

`push` retains its existing source/payload-only synchronization behavior.
Use `push-dynamic` for nested consumer rebuilds. Both commands use the same
resource pipeline, Python SDK parser, target pin, and SDK generation step.

## Target and update safeguards

Flow uses the connection saved by this project's native Python SDK setup.
`POLY_API_BASE_URL` and `POLY_API_KEY` are optional overrides, not required env
file entries. `BASE_URL` / `API_KEY` and older `POLYAPI_*` aliases also work.
Precedence is selected file, shell, then saved SDK setup, resolved per field.
For example, a key-only override retains the configured URL. Explicit empty
values do not silently use saved defaults. Native SDK calls and generation use
the same resolved pair. `build-schema` also uses the saved URL unless an explicit
spec source or URL override is provided.

Keep separate environment files for separate targets and select one with
`ENVPATH`. Each must retain its own verified `TARGET_ENV_ID`, regardless of
where the connection comes from. This is the environment's ID, not a namespace,
tenant ID, or display name. Kickstart and `flow setup` verify and save it; for
manual configuration, use [target pinning](../docs/SETUP.md#pin-the-target-environment).

Flow loads `ENVPATH`, or root `.env` when omitted. The selected file must
declare `TARGET_ENV_ID`; `GET /whoami` must report that exact environment
before synchronization proceeds, including deployment dry runs. The pin must
come from the file, not only a shell export, and changing it does not change
the configured connection. Training, cleanup previews, and logs also verify it;
offline training previews and offline dependency reports do not. Direct SDK
calls and workflow runtime tests do not enforce this Flow guard.

`POLYAPI_NAMESPACE` limits local contexts
and orphan ownership. `POLYAPI_NAMESPACES` may provide a comma-separated list
of explicitly owned roots instead.

`POLY_DEPLOY_GENERATE_CONTEXTS` limits SDK generation after a push to a
comma-separated list of contexts, passed to `polyapi generate --contexts`. Each
entry may use `*` for one context segment or `**` for any number of segments,
for example `example.*.clients` or `example.**`; PolyAPI expands the patterns.
Patterns cannot be combined with `POLY_DEPLOY_EXCLUDE_ORPHAN_CONTEXTS`, because
Flow cannot prove that a pattern skips the excluded contexts.

`POLY_DEPLOY_SKIP_PATHS` excludes a comma-separated list of files or directories
from `push` and `push-dynamic` deployment scans. Paths are relative to the
repository root, and directory entries include their descendants; glob patterns
are not supported. For example:

```env
POLY_DEPLOY_SKIP_PATHS=workflows/src/sample_workflow
```

Merge these with existing exclusions. Online deployment previews load the same
file settings, and `--paths` cannot override exclusions. Offline graph reports
do not load `ENVPATH` and do not verify the selected file's exclusions.
An excluded consumer needed by `push-dynamic`
blocks the plan rather than being deployed despite the exclusion. Skipped local
files still count during orphan detection, so this setting does not delete
existing samples. It does not limit explicit training or context-based cleanup
commands. See [skipping samples](../docs/SETUP.md#skip-sample-deployments) for
enabling a sample again while following its tutorial.

`GIT_PROD_BRANCH` defaults to `main`, and `GIT_PROD_SKIP_BRANCHES` to `develop`.
Bindings use `branch:path/to/file.env`; a bare filename resolves under `env/`.
The sample uses explicit repository-relative paths.
Dry runs resolve references to local resources planned in the same push, so a
first deployment can be previewed before those resources have remote IDs.

`POLY_EXEC_API_KEY` supplies the execution key sent with server-function
deployments as `executionApiKey`. It is optional but recommended in development;
kickstart leaves its example commented out in `dev.env`.
Production-sensitive real pushes require it and interactive `PROD` confirmation.
`POLY_API_KEY` authenticates deployment requests. Dry runs do not write remote
resources.

`--skip-validation "I know what am doing"` acknowledges the initial
scope, branch/environment-file mismatch, and production confirmation without
prompting. The phrase must match exactly. It does not bypass the environment
pin, production key, namespace checks, JSON schema validation, missing environment
placeholders, OTP, or subscription recreation confirmation.

All selected Python functions and JSON artefacts are validated before deployment
writes. The default stops on an invalid input. `--skip-invalid` reports and skips
invalid files while deploying valid ones. When any file is skipped this way,
orphan detection/deletion is disabled because local ownership is incomplete.

Runtime imports must be installed in the project's Python environment and
resolvable by the pinned SDK's dependency discovery. Missing imports or package
metadata fail preflight. Parsing can substitute generated PolyAPI namespaces
before the first SDK generation; it never substitutes third-party dependencies.

`OTP_ENABLED=true` supplies an interactively entered `x-otp` for writes.
Flow's modification-time guard blocks older local changes. Set
`POLY_DEPLOY_USE_MTIME_GUARD=false` to compare content only; `--force` overrides
the guard and unchanged checks. AI functions and Canopy compare their content
directly. For subscriptions, `--force` has the destructive meaning described
below.

Existing SECRET, OBSCURED, and PARTIAL Vari values are protected even with
`--force` unless
`POLY_DEPLOY_UPDATE_EXISTING_SECRET_VARIABLES=true`. Forced OBSCURED updates can
change metadata while preserving the value. Protection uses both local and remote
secrecy, and blocks recreation of a protected remote variable without that opt-in.
Existing PARTIAL variables can receive metadata updates while preserving their
entire value; this does not enable creation of deprecated PARTIAL variables.
`POLY_DEPLOY_RECREATE_VARIABLE_ON_SECRECY_CHANGE` controls recreation on
secrecy-level changes. Review these settings before modifying secret Vari.

`{{UPPERCASE_ENV_NAME}}` placeholders are substituted from environment values.
Missing values produce a confirmation prompt before synchronization.
Do not put resolved secrets in artefact files.

## Server function settings

Server-function `polyConfig` accepts two runtime settings:

```python
polyConfig: PolyServerFunction = {
    "name": "process_order",
    "context": "example.orders",
    "server_side_async": True,
    "container_concurrency": 4,
}
```

- `server_side_async` ("Run in Background") makes PolyAPI answer each call with
  `202` and an execution ID, and lets a run continue past 30 minutes. Generated
  SDK callers then receive that execution reference instead of the result.
- `container_concurrency` limits concurrent requests per container. Use a
  non-negative whole number, or `None` to remove the override. Omit it to leave
  the deployed value alone.

Both apply only to server functions. Function manifests use `serverSideAsync`
and `containerConcurrency`. The installed SDK's `PolyServerFunction` type does
not declare these keys yet, so a strict type checker may flag them; Flow reads
them from the literal. Autoscaling fields are reserved for super admins and are
not supported in `polyConfig`.

When only these settings differ from the deployed function, Flow sends
`PATCH /functions/server/{id}` instead of uploading the code again. PolyAPI still
rolls out a new revision with the same code, and the deployed source keeps its
previous `polyConfig` text until the next code change. Flow ignores those two
keys when comparing source. With a code change, Flow deploys the code and then
patches `containerConcurrency`; it does the same right after creating a function.
A declared value is re-applied after every code deployment, even when PolyAPI
already stores it, because a code deployment currently drops the override at
the runtime level.
`--force` redeploys the code. `push-dynamic` plans settings-only changes the same
way, without rebuilding consumers.

### Cache the Poly library

```python
polyConfig: PolyServerFunction = {
    "name": "process_order",
    "context": "example.orders",
    "cache_poly_library": True,
}
```

By default every container start builds the Poly library again. With
`cache_poly_library` on, it is built once per deploy and reused, so replicas
added under load start quickly. Use it for always-on functions. Function
manifests use `cachePolyLibrary`.

- **Set it to `False` to turn it off.** Removing the key sends nothing, and the
  function keeps the value it already has.
- Changing it is a code change: the next push redeploys the function.
- A running function keeps the library built for its deploy. `push-dynamic`
  redeploys every server function that uses a changed client function. A plain
  `push` of a client function does not, so redeploy those functions yourself.

## Jobs

Interval schedules accept a whole number of minutes, or a duration string:

```json
{"schedule": {"type": "interval", "value": "30s"}}
```

`5` and `"5"` mean five minutes; `"30s"`, `"15m"`, and `"2h"` are durations.
The minimum is 10 seconds, and Flow rejects shorter or malformed values before
any write. PolyAPI reports whole minutes as a number and other intervals as a
seconds string, so Flow compares intervals in seconds: `"60s"`, `"1m"`, and a
deployed `1` are the same schedule and do not cause an update.

Run a deployed job once, outside its schedule, by exact name or ID:

```bash
flow jobs run example_motd
ENVPATH=workflows/dev.env uv run --locked python -m cli.operations jobs run example_motd --dry-run
```

The command uses the same target pin and production safeguards as other
operations. It queues the run and prints its `runId`; it does not wait for the
run to finish. `--dry-run` only finds the job.

## Webhooks

A webhook can call a server function directly, without a trigger:

```json
{
  "serverFunction": {
    "functionContext": "example.sample_workflow",
    "functionName": "motd_server"
  }
}
```

Flow resolves the reference to `serverFunctionId` and includes it in change
detection. Set `"serverFunction": null` to disconnect a function; omit the field
to leave the deployed connection unchanged. Raw `serverFunctionId` values are
rejected.

A binding replaces the webhook's triggers. In the webhook's own environment,
each call runs the bound function with the same `(event, headers, params)`
arguments a trigger would pass, returns that function's response, and skips
every trigger sourced from the webhook; listeners are still notified. Before
any remote write, local validation therefore fails when a webhook has a
non-null `serverFunction` and any local trigger artefact names it as `source`,
whatever that trigger's destination. The error names the webhook and trigger
files; remove the trigger or the binding. The check covers every local webhook
and trigger, so it also applies to `--types webhooks` or `--types triggers`
pushes. `--skip-invalid` does not skip it.

Prefer a binding for a webhook that calls one function and returns its result.
Keep a trigger instead, without a binding, for fire-and-forget delivery
(`waitForResponse: false`) or to fan one webhook out to several functions.
Deleting a local trigger artefact does not remove the deployed trigger; see
[Upgrading Flow](../docs/UPGRADING_FLOW.md) for the cleanup.

## AI functions

See `workflows/src/sample_workflow/artefacts/ai-functions/uplifting_weather.json`.
The enabled weather AI example uses two Open-Meteo API tools trained from its
bundled specifications. It needs no weather account, API key, or trial for
evaluation. Follow [the weather setup](../workflows/src/sample_workflow/OVERVIEW.md#weather-ai)
to train those tools in the project namespace before deploying the AI function.
The target still needs the selected AI model/provider. Generic variable-backed
tool arguments remain supported as shown below.

Tool references use exact accessible API, server, or client functions:

```json
{
  "functionName": "lookup",
  "functionContext": "example.tools",
  "argumentConfig": [
    {
      "key": "token",
      "source": "variable",
      "variableName": "provider_token",
      "variableContext": "example.configuration"
    }
  ]
}
```

For a Vari-backed system prompt, replace `systemPrompt` with:

```json
{
  "systemPromptVariable": {
    "variableName": "system_prompt",
    "variableContext": "example.configuration"
  }
}
```

Voice functions can verify Twilio's webhook signature with your own auth token.
Reference a SECRET Vari in the function's environment:

```json
{
  "twilioAuthTokenVariable": {
    "variableName": "twilio_auth_token",
    "variableContext": "example.configuration"
  },
  "voiceInitialMessage": null
}
```

Flow resolves it to `twilioAuthTokenVariableId` and stops before any write if
the function's `type` is not `VOICE` or the variable is not SECRET. Set `twilioAuthTokenVariable` to `null` to return to
the platform's Twilio credentials. `voiceInitialMessage: null` skips the spoken
"please wait" greeting.

`outputSchema` and `errorSchema` must describe an object at the root, because
structured output does not support root primitives, arrays, unions, `enum`, or
`const`. Flow checks this locally, following a root `$ref` into the schema's own
definitions.

For AI artefacts, use portable references instead of environment-specific `id`,
`variableId`, `systemPromptVariableId`, or `twilioAuthTokenVariableId` values. Resolution fails on missing or ambiguous
references. Create/update payloads are checked against the JSON schemas in
`cli/schemas/`. Context/provider changes are not patched
automatically. Omitted fields are preserved; explicit empty arrays remove
tools or arguments.

When comparing AI function and MCP server tools, Flow ignores fields the
platform adds, but compares each `hardcoded` value whole: removing a property
from a JSON value, or an entry from an array, updates the deployed binding.

## MCP servers

An MCP server exposes selected PolyAPI functions as tools to MCP clients such as
coding agents and chat assistants. Keep each server in
`artefacts/mcp-servers/<name>.json`:

```json
{
  "name": "example-weather-tools",
  "description": "Current weather lookup for MCP clients.",
  "enabled": true,
  "isPublic": false,
  "toolFunctions": [
    {
      "functionName": "searchLocations",
      "functionContext": "example.sample_workflow",
      "argumentConfig": [
        { "key": "name", "source": "ai" },
        {
          "key": "hostUrl",
          "source": "hardcoded",
          "value": "https://geocoding-api.open-meteo.com"
        }
      ]
    }
  ]
}
```

A tool can also show a widget. Each widget setting reads a namespace-owned Vari:

```json
{
  "functionName": "getCurrentWeather",
  "functionContext": "example.sample_workflow",
  "widget": {
    "enabled": true,
    "settings": [
      {
        "key": "theme",
        "variable": {
          "variableName": "weather_widget_theme",
          "variableContext": "example.sample_workflow"
        }
      }
    ]
  }
}
```

Flow resolves each `variable` to `variableId`; setting keys must be unique.

Tool references use `functionName` and `functionContext` and resolve against
API and server functions in the target environment, the only tools the MCP
endpoint can call. Client functions run in the caller's process, and functions
shared from other environments or tenants are out of the endpoint's reach;
Flow rejects either kind, with the reason, before any write. Each
`argumentConfig` entry uses the AI function sources: `ai` (the MCP client
supplies it), `hardcoded`, `argument`, or a namespace-owned `variable`.
For OAuth, set `oauthClientId`, `oauthRedirectUris`, and
`oauthClientSecretVariable` with `variableName` and `variableContext`; use
`null` to clear the client ID or secret. Remote IDs such as `toolFunctionIds`,
`oauthClientSecretVariableId`, `environmentId`, and `mcpUrl` are rejected.

MCP servers have no namespace context. Flow therefore identifies each one by
its exact `name` in the environment verified by `TARGET_ENV_ID`: it creates the
server when that name is absent and PATCHes only changed fields when it exists.
An artefact's `toolFunctions` list is the server's complete tool list: removing
an entry removes that tool, and Flow also clears the legacy `toolFunctionIds`
of servers created with it, which would otherwise stay callable.
Choose a name that is unique in the target environment; duplicate local or
remote names stop the sync before any write. Because Flow cannot tell which
remote servers belong to this project, it never reports or deletes MCP servers
as orphans, and `delete-content` does not cover them. Remove retired servers
deliberately in PolyAPI.

Flow prints each server's MCP URL, `https://<instance>/mcp-servers/<id>/mcp`,
after it is created, updated, or found unchanged; only `GET /mcp-servers/{id}`
returns it. Deploy the tool functions first, then sync only the servers:

```bash
ENVPATH=workflows/dev.env uv run --locked python cli/flow.py push --paths sample_workflow --types mcp-servers --dry-run
```

MCP clients see each tool as its context and name joined with underscores, for
example `example_sample_workflow_searchLocations`, with the function's own
description. Only `ai` arguments become tool inputs: PolyAPI applies
`hardcoded`, `argument`, and `variable` bindings without showing them to the
client, and hardcoded values keep their JSON type.

Access depends on `isPublic`:

- `isPublic: true`: any client with the URL can list and call the tools without
  signing in. Flow warns about it on every push.
- `isPublic: false`: PolyAPI rejects anonymous requests and PolyAPI keys and
  expects an OAuth access token. Without OAuth settings, the server's OAuth
  metadata names no authorization server, so MCP clients cannot sign in.
  Configure `oauthClientId` and `oauthClientSecretVariable` before sharing a
  private server; a complete OAuth sign-in has not yet been verified with Flow.
  When `oauthRedirectUris` is omitted, PolyAPI adds the claude.ai and ChatGPT
  connector callbacks.

## Table data

Keep reference rows, such as hotel metadata or message templates, in Git and
sync them into their Tabi table by key. The `table-data` type runs right after
`tables`. One file lists rows of one table:

```json
{
  "context": "example.configurations",
  "name": "hotel_metadata",
  "description": "Hotels the integrations serve.",
  "key": "hotel_id",
  "rows": [
    { "hotel_id": "PRG1", "name": "Hotel Prague", "enabled": true },
    { "hotel_id": "BER1", "name": "Hotel Berlin", "settings": { "floor": 2 } }
  ]
}
```

- Put it in the table's workflow at `artefacts/tabi/data/<file>.json`. The file
  name does not matter: `context` and `name` say which table it fills, and a
  table may have several files. Files in `data/` sync to every environment.
  Files in `data/<environment>/` sync only where the selected environment file
  sets `POLY_DEPLOY_TABLE_DATA_ENV` to that folder's name, such as `dev` or
  `prod`. Like `TARGET_ENV_ID`, only the selected file counts: a shell export,
  CI variable or other env layer is ignored with a warning, so one
  environment's rows never reach another environment's target. A run warns
  when the setting is missing but environment folders exist, or names a folder
  that does not exist. When both folders hold a row with the same key, the
  environment row overlays the shared one, column by column. A key listed
  twice at one level is an error, and so is a file nested deeper than
  `data/<environment>/`.
- Data files are plain JSON, read as written: no comments and no
  `{{ENV_NAME}}` substitution, so content such as templates keeps its own
  placeholders. Use an environment folder for values that differ between
  environments, and never put secrets in data files.
- `key` is the column, or list of columns, that identifies a row. It cannot be
  `id`, `createdAt` or `updatedAt`, which Tabi generates; rows cannot set them
  either. Write whole numbers beyond 2^53, such as large `bigint` IDs, as
  strings: JSON numbers cannot carry them exactly, so validation rejects them.
- A row the table lacks is inserted. It must set every required column without
  a default, and the columns it omits get their defaults. A row whose listed
  columns differ is updated in those columns only, plus `updatedAt`, so columns
  the file omits keep their values, such as settings edited in an app. A row
  may therefore list just its key and the columns it changes.
- A row changed in its table (`updatedAt`) at or after the last Git commit of
  its file is blocked unless `--force-table-data`, so pushing an older checkout
  does not overwrite what someone saved in an app. Plain `--force` leaves table
  rows alone, and `POLY_DEPLOY_USE_MTIME_GUARD=false` turns the check off as
  for other resources. A file with uncommitted changes counts by its
  modification time, and the time is when the change was committed, not
  merged. The check dates the whole file: once any change to a file is
  committed, its rows no longer block for app edits made before that commit.
  Keep rows that people edit in apps one per file. A shallow clone, such as a
  CI checkout with `fetch-depth: 1`, may not hold a file's last change; its
  changed rows are then blocked until the full history is fetched
  (`fetch-depth: 0`). `--force-table-data` overwrites blocked rows, but does not
  rewrite unchanged ones.
- Rows that no file lists are reported and kept; `--prune-table-data` deletes
  them. Rows that another environment folder lists are never pruned, whatever
  this run's `POLY_DEPLOY_TABLE_DATA_ENV` is, and a run prunes nothing while a
  data file it cannot read could list the rows. Table rows without key values,
  such as rows a workflow wrote, count as rows no file lists. A scoped run
  (`--paths`) selects whole tables: every file of a table with a file in
  scope, so the rows of its other files are never pruned.
- Values and keys compare as the column stores them: numbers by exact value,
  timestamps and dates as instants (UTC without an offset), UUIDs ignoring
  case, and JSON ignoring key order. A second sync of the same files changes
  nothing. A key that several table rows hold stops the table when a file
  lists it.
- Local validation runs before any write and covers every environment folder
  of the selected tables, so a broken prod file fails a dev push. It checks the
  document, the key, duplicate keys and, when the table's definition is in the
  project, unknown columns and nulls in required columns. Messages name files,
  rows (by key) and columns, not other values. With `--skip-invalid`, a table
  is skipped only where the run would read the invalid file. At sync time the
  rows are checked against the deployed table, and a new row missing a
  required value stops that table before anything is written to it.
- The table must exist; a dry run plans the rows of a table the same push would
  create. The plan names up to 10 keys per change. Inserts are sent up to 100
  rows and 768 KB per request, updates one row per request, and deletions 100
  rows per request. Tabi sends equal values in one request as one query
  parameter, so Flow writes a row in several requests when one value appears in
  columns of two types, such as `0` in an integer and a numeric column.

## Canopy

Copy `designs/examples/canopy.json` into a workflow's `artefacts/canopy/`
folder and replace its empty collections with your application configuration.
Prefer a project-prefixed subpath such as `example-workflow`.

Target selection checks, in order: a `CANOPY_APP_IDS` override by subpath,
a saved artefact `id`, an exact subpath, then a unique name. Overrides accept
JSON (`{"example-workflow":"application-id"}`) or comma-separated
`subpath=id` entries. Overrides must identify an accessible application;
ambiguous targets fail before writes. A saved ID from a different environment
falls back to subpath/name.

`publicAccess: true` lets anyone with the application's link use it without
signing in. It only applies to PUBLIC applications, so Flow requires
`"visibility": "PUBLIC"` in the artefact and stops if the deployed application
is not PUBLIC. When a push would newly enable it, Flow asks for `[y/N]`
confirmation in an interactive terminal; without one, it skips that
application with a warning and reports it as blocked. Dry runs only warn.

`description` and creation-time `visibility` are application metadata.
Configuration goes to `/applications/{id}/config`; description changes use
the metadata endpoint. An omitted description is preserved. Creation writes
the returned ID into the source, leaving environment placeholders unresolved.
JSONC writeback produces ordinary JSON and removes comments. Dry runs never
rewrite the source. Canopy applications are not inferred as orphans.

## GraphQL subscriptions

`designs/examples/subscription.json` is reference-only. Before moving it into
`artefacts/subscriptions/`, supply a real provider URL/query, implement its
destination server function, and define its credential Vari. It deliberately
uses `example.invalid` and remains disabled.

Use `destination.functionContext` / `destination.functionName` for the
handler. Nested `paramsObject` values may use:

```json
{
  "type": "PolyVariable",
  "variableContext": "example.streaming",
  "variableName": "provider_token",
  "path": null
}
```

Flow resolves references to IDs in memory. Raw `functionId`, `paramsVariableId`,
and `paramsSfxId` are not portable template inputs.

Flow reads each existing subscription and compares the fields the artefact
declares:

- Unchanged subscriptions are skipped.
- `description`, `visibility`, `ownerUserId`, `enabled`, `functionParams`,
  `ohipMaintainOffset`, `eventInactivityThresholdMs`, and `queueId` changes are
  sent with `PATCH /subscriptions/graphql/{id}` to the existing stream. Enabling,
  disabling, and inactivity settings apply without a restart; PolyAPI restarts
  the connection itself for `functionParams` and `ohipMaintainOffset`. Dry runs
  list the fields they would update.
- `type`, `transportProtocol`, `websocketUrl`, `query`, and the destination
  function are structural. Flow reports such a subscription as blocked.

PolyAPI stores `paramsObject` redacted and does not return the OHIP offset
selection, so Flow cannot detect changes to them. `--force` on a subscription
without structural changes patches every declared setting and resends
`paramsObject`. `ohipOffsetSelection` and `ohipOffset` apply only at creation.

For structural changes, `--force` requests recreation: preview first, then
type `YES` interactively for each stream. Flow deletes it, waits 30 seconds for
its connection to close, and creates the replacement once. Offsets may reset.
If creation fails after deletion, inspect the environment before rerunning; the
old subscription has already been removed.

## Orphans and recovery

Full pushes report managed orphans. `--delete-orphans` explicitly removes
namespace-owned resources missing from the complete local artefact set.
Table rows are not orphans; see `--prune-table-data` under [table data](#table-data).
Scoped pushes never delete orphans. Skipped paths retain ownership.
Canopy applications are excluded from orphan inference.

Shared function and webhook references are supported. Jobs and triggers targeting
shared functions must use project-prefixed names to establish ownership. Shared
functions and webhooks are excluded from orphan deletion.

`--resume` reuses `.flow_resume.json` for core resources after an interrupted
push to the same verified instance URL and environment ID. Legacy or different-target
state is ignored only when it has no unfinished dependency deployment. Saves
atomically replace the previous snapshot after writing and flushing the new file.
Unreadable or malformed state stops the run; restore a valid snapshot before
continuing. If recovery is impossible, explicitly rebuild the affected dependency
tree before discarding the state. Completed entries are skipped only when their
current payload matches the saved fingerprint; identity-only entries are reconciled again.
Trigger entries also use repository-relative paths, so matching filenames in
different workflows remain distinct. `--force` bypasses resume skips.
Sensitive Vari values are never fingerprinted: OBSCURED, PARTIAL, and SECRET
variables are reconciled under the normal secret-update safeguards on every run.
AI functions, Canopy, and subscriptions re-read remote state instead. A blocked
or failed resource gives the command a nonzero exit status.

`--adopt-orphans` can reconstruct supported core resources locally. Select
explicit core `--types`; adoption is not implemented for AI functions,
Canopy, or subscriptions.

## OpenAPI training, cleanup, and logs

`cli.operations` provides OpenAPI translation, AI metadata enrichment, model
training, scoped cleanup, and server-function logs. Mutating commands use Flow's
environment pin, production checks, and OTP handling. Function parsing and
generated clients use the pinned `polyapi-python` SDK.

```bash
# Local input preview; no provider requests.
ENVPATH=workflows/dev.env uv run --locked python -m cli.operations train-openapi workflows/src/sample_workflow/artefacts/specs/motd --context example.sample_workflow --dry-run
# Translate, enrich with AI, save models, train, and regenerate the Python SDK.
ENVPATH=workflows/dev.env uv run --locked python -m cli.operations train-openapi workflows/src/sample_workflow/artefacts/specs/motd --context example.sample_workflow
# Preview cleanup in this exact context. Add --include-children for descendants.
ENVPATH=workflows/dev.env uv run --locked python -m cli.operations delete-content --context example.sample_workflow --types api-functions,variables
# Retrieve a single log page from an explicitly selected server function.
ENVPATH=workflows/dev.env uv run --locked python -m cli.operations logs FUNCTION_ID --page 1 --page-size 100 --limit 100
```

Before saving or training a translated model, Flow restores required header API
keys omitted by translation, using operation security overrides and one security
alternative. Existing Authorization prefixes and native authentication are kept;
missing keys receive separate required string arguments. Ambiguous operation
mappings or invalid security references stop training. The API-key endpoint
validator accepts both native `key` and `value` entries, including after schema
refresh. Already trained functions must be retrained to receive these headers.

Training accepts OpenAPI 3.x and Swagger 2.0 JSON/YAML, a file or folder, and
`{file}` in the target context. `hostUrl` becomes an API argument so the sample
can inject a SECRET host at normal API execution. By default, API functions and
webhooks receive AI-generated names/descriptions; function argument metadata is
enriched too. The requested context remains authoritative.
`--disable-ai` explicitly retains translated metadata, and repeatable
`--rename FROM TO` replaces a whole identifier and its model references.
An enrichment request failure warns and retains the original metadata;
invalid or duplicate final identities stop training.

`--generate-only` saves translated `.poly.json` models for review without
training resources. `train-model PATH` trains a saved model; `--dry-run` validates
and previews it. Existing model files are preserved unless `--overwrite-model`
is explicit. Schema dependencies are ordered before training, and cross-file
identity collisions fail before resource upserts. A failed training request stops
immediately, leaving saved models available for an idempotent retry.

The pinned Python SDK cannot generate typed bindings for recursive schema
references. Normal training rejects known schema cycles before any resource
upsert. Use explicit `--skip-generate` with `train-openapi` or `train-model` to
train recursive contracts unchanged without refreshing the SDK. The same guard
applies to saved-model previews. `--generate-only` can export recursive models
for review because it neither trains resources nor generates the SDK. Do not
regenerate typed bindings for those cycles with the current SDK; resolve the SDK
limitation or deliberately review a schema redesign first.

`delete-content --context` matches an exact context, plus descendants with
`--include-children`; it does not expand wildcard patterns.

Cleanup always previews metadata first. `--apply` requires typing `DELETE` in an
interactive terminal. Every delete is followed by a 404 readback; an uncertain
result stops the command. Jobs and triggers qualify only when all referenced
server functions are known and inside the requested context scope. Their
references are removed before function/schema resources. No values are printed.

Training, cleanup, and logs prompt for missing source/context/resource/function
arguments in an interactive terminal. Automation must supply those arguments.
Cleanup still needs `--apply` and its separate `DELETE` confirmation.

Logs use the server-function logs endpoint with page, page size, limit, and
optional `--keyword` filters. Output formats timestamps, severity, messages and
details; `--raw` prints JSON. Use `--page` / `--page-size`, or their aliases
`--logs-page` / `--logs-page-size`. Limit defaults to page size.
These commands run only when explicitly invoked.

After loading the shell helper, the same commands are also available as
`flow train-openapi`, `flow train-model`, and `flow delete-content`. The
`python -m cli.operations` entry point remains supported.

Repeat `--operation-id ID` on `train-openapi` to select original operation IDs
before translation or AI enrichment. Each requested ID must match exactly once
in each input spec. Only selected operations, shared path parameters and their
transitively referenced schemas are retained. Selection requires bundled local
references; bundle external `$ref` files first. Omit the option to train all
operations. For example:

```bash
flow train-openapi designs/crm.json --context example.crm --operation-id validatePhone --operation-id getProfile
```

Descriptions are converted from HTML to readable plain text, including argument
and schema descriptions, after AI enrichment. Request bodies, examples, defaults
and the original spec are unchanged. Invalid schema identifiers such as `200`
are normalized to `Schema200` with references updated in a temporary document.
Valid recursive schemas are preserved; other dependencies are ordered before
the schemas and functions that use them.

Recursive schema training is enabled by default. The pinned Python SDK can skip
recursive schema types during SDK generation; inspect its warnings when a
contract contains recursion. Platform training and SDK type generation are
separate checks.

## Schema refresh

```bash
ENVPATH=workflows/dev.env make build-schema
uv run --locked python -m cli.schema_refresh --source designs/platform-openapi.json
ENVPATH=workflows/dev.env uv run --locked python cli/flow.py push --build-schema --dry-run
```

`make build-schema` runs the standalone command. Schema-source precedence is:

1. `--source`: an explicit public OpenAPI URL or local JSON/YAML file.
2. `POLYAPI_OPENAPI_SPEC_URL`: an override from the selected environment.
3. `<POLY_API_BASE_URL>/swagger-json`: the configured instance's platform contract.

There is no fixed regional fallback. If none of these is configured, refresh
stops before making a request or replacing schema files. The selected `ENVPATH`
is loaded by the Flow environment loader, so schema refresh follows the same
instance as deployment unless you explicitly override the schema source.
Downloads carry no API credentials and do not follow redirects.

Refresh rebuilds endpoint JSON validators under `cli/schemas/`, including local
component references and the known platform schema corrections. All contracts
are resolved and checked before files are replaced. This includes the MCP server
create and update contracts. Missing optional AI function or MCP server endpoints
retain their existing validators. Review the resulting changes before committing.

`POLYAPI_DESIGNS_DIR` or `--designs-dir` selects a directory containing one local
OpenAPI document. Its component schemas are emitted to
`cli/generated/openapi-schemas.json` for Python's `jsonschema.Draft7Validator`.
Multiple documents require a narrower directory. Deployed SDK types come from
the Python SDK's normal generation step.

`push --build-schema` refreshes validators before preflight and sync. With
`--dry-run`, schema files still change locally; provider resources do not.

## Verification

Run `make check`. Unit tests cover opaque reference identity, API errors, error
handler calls, tool/Vari binding, dry runs, ambiguous/shared references,
namespace deletion boundaries, production/OTP guards, training, and cleanup
confirmation/readback. They mock HTTP transport; only explicitly enabled
integration tests contact a provider. Deployment, live secret resolution,
alerts, AI invocation, and stream recreation require target-specific checks.
