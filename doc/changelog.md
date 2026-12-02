# What's new

User-visible changes per release. The [full changelog](https://github.com/gripsack-dev/gripsack/blob/{release_source}/CHANGELOG.md) and [release downloads](https://github.com/gripsack-dev/gripsack/releases) live with the source. This site documents core **{core_version}**.

## 0.63.0 — Shell bodies you can trust before they run

- **`` sh`…` `` for host-shell hooks.** Hooks that drive host tools (an editor CLI, `claude mcp add`, `jq` over your own settings) no longer need a pinned Bash package or an inline `exec(["/bin/sh", "-c", script])` string. An `sh` body runs on the host's `/bin/sh` with `-e -u`, because POSIX `sh` has no `pipefail`, and the plan prints the command. The body is dedented, interpolation is rejected, and values arrive through typed `.env()`. `.with(packageCommand(...))` pins an interpreter instead. [Host shell hooks](tasks.md#host-shell-hooks).
- **Bash syntax errors stop `apply` before anything is linked.** Every `bash` hook and file-check body is parsed with `bash -n` (extglob enabled) before the generation flips. A syntax error refuses the apply, leaves your files and the current generation untouched, and points at the line in `gripsack.ts`. `grip plan` and `grip check` still run nothing. [Literal Bash bodies](tasks.md#literal-bash-bodies).
- **Strict mode, relaxed on purpose.** The docs now show how a body relaxes the fixed strict mode visibly (`set +e`, `cmd || true`), and recommend keeping long scripts as repository files with a `pre_flip` `sh -n` check. [Host shell hooks](tasks.md#host-shell-hooks).
- **Security.** Workspace-sharing signatures move to `ed25519-dalek` 3.0 on `curve25519-dalek` 5.1, fixing [RUSTSEC-2026-0620](https://rustsec.org/advisories/RUSTSEC-2026-0620).

## 0.62.0 — Upgrades without lock traps, and a store that says what it's doing

- **`grip shell` exits cleanly.** Leaving `grip shell` (or `grip run --env … -- bash -i`) from a job-control shell left grip stopped (`[1]+ Stopped grip shell …`), with the terminal unrestored and the run's store lease held. An intermittent "Stopped" when the shell started is fixed too. [Run where you work](environments.md#run-where-you-work).
- **One step after installing a new grip.** `grip update --refresh` re-pins the SDK this grip embeds in `gripsack.lock` and nothing else: it resolves no output and moves no package pin. The refusal on the first `plan`/`apply` after an upgrade names it. [Upgrading](install.md#upgrading).
- **Renamed or removed outputs leave the lock.** Every `grip update` (bare, for one output, or `--refresh`) drops pins of outputs that are no longer declared, and `--check` lists them. Only this machine's platform entries are pruned. [Update deliberately](fetchers.md#update-deliberately).
- **No more silent waits.** A command that waits for another grip says so: `waiting for the gripsack lock (held by pid 4242: grip update)…`. `grip store-verify` names what it is scanning and ends with a summary line. Managed launchers still wait quietly. [Diagnostics](runs.md#diagnostics).
- `grip gc` and rollback work again on homes that still keep a generation written before 2026-09-27; every `gc` there failed with `data did not match any variant of untagged enum Wire`.
- The first-use prompt for a `--repo <git url>` says the repository was evaluated in grip's sandbox and nothing was fetched or written outside grip's cache. [Trust and review](safety.md#trust-and-review).
- **Upgrade safety.** The release's upgrade gate also repairs a store entry the previous release wrote and requires the next apply to restore it, and the candidate's first apply runs without `--yes`. A checked-in corpus of the metadata 0.61.0 persisted fails the build if this release decodes, re-encodes or hashes any of it differently.

## 0.61.0 — Project environments where you work, and an upgrade gate

- **`grip run` / `grip shell` start in your directory.** With `--repo`, they used to run in the workspace root; now `grip run --repo ~/dotfiles --env cpp -- g++ main.cpp` compiles `./main.cpp`. `--cwd <dir>` picks another directory, and a missing one is refused before anything is evaluated. Without `--repo` nothing changes; `grip task` still runs in the checkout. [Run where you work](environments.md#run-where-you-work).
- **Plain strings in `env`.** `environment({ env: { CC: "gcc" } })` works, as do `exec`/`runBash` env maps and the fluent `.env(name, value)`; the emitted IR is byte-identical to `lit("gcc")`. Anything else is refused naming the key and the accepted forms. [Literal values](environments.md#typed-artifact-environment-values).
- **C/C++ toolchains: a warning before the link error.** A Conda `gcc`/`gxx` environment locked with a `sysroot_linux-64` older than glibc 2.34 realizes on a newer host but `g++ main.cpp` fails with `undefined reference to dladdr@GLIBC_2.2.5`. `grip check`, `run` and `shell` warn (W301) and name the pin that fixes it. [A GCC 15 toolchain](environments.md#a-gcc-toolchain).
- `grip self-update --check --version X.Y.Z` confirms the version against this platform's release asset and says "not found" instead of announcing a version that was never published. [Upgrading](install.md#upgrading).
- A grip built from source no longer evaluates with a stale SDK left by a release of the same version.
- **Upgrade gate.** The release smoke installs the previous release, applies a workspace with a release package, a Conda environment, a managed launcher and copied, linked and managed-block files over two generations, then swaps in the candidate. It must plan no changes, apply as a no-op, run the launcher, pass `store-verify`, roll back and `gc`.

## 0.60.0 — Upgrading from 0.58 works again

- **Upgrade fix.** After upgrading to 0.59, a store written by an earlier release made `grip check`, `plan` and `apply` fail for workspaces with Conda or Pixi packages ("same package identity names a different producer/runtime/command receipt"). Package reuse now compares only the fields that define a package; the system-library detail 0.59 records is measured again from the hash-pinned prefix and no longer decides reuse. Upgrade in place; no store cleanup is needed.
- A package receipt that cannot be reused names the output, its store path and the fields that differ.

## 0.59.0 — No approval step, fast launchers, wider Conda

- **No approval step.** `grip trust add`/`inspect`, `trust.toml` and `GRIPSACK_TRUST_ALL` are gone; stale trust files are ignored. Local repositories are trusted. A `--repo <git url>` is trusted on first use, once per origin; `grip trust list` and `grip trust remove <url>` manage those. `grip plan` lists new hook bodies, fetch domains and destinations outside `~`, and `grip apply` confirms on a terminal only when they are new. The global `--yes` is for scripts and CI. [Trust and review](safety.md#trust-and-review).
- **Store and launchers.** Published store entries are read-only, so a tool such as Python cannot corrupt one with `__pycache__`. Launchers admit only the command they run (about 190 ms to 55 ms for a 30-package environment); `grip store-verify` detects tampering anywhere in a payload. `symlinkTo(artifactFile(...))` links into the realized package, so prefix-relative tools such as conda `tmux` and `helix` work. [Launchers](safety.md#host-libraries-and-launchers), [package artifacts](adopting.md#package-artifacts-and-launchers).
- **Conda.** Export-only `activate.d` scripts are evaluated, never executed, and apply in shells, `grip run`, tasks and wrappers; link scripts and other scripts are still refused by name. conda `gcc`/`gxx` works, and an environment without `abi` admits `abi: "gnu"` members. [Activation scripts](environments.md#activation-scripts-gcc-and-abi).
- **Diagnostics.** Errors name the path, output and declaration, spans point at the call site of your own helpers, and a dangling symlink above a destination is a conflict. [Diagnostics](runs.md#diagnostics).
- **GitHub API budget.** Anonymous 1/min with a burst of 5; authenticated 30/min; rate-limit headers are learned from every response. Set `GITHUB_TOKEN` or `GH_TOKEN`. [Budget](fetchers.md#github-api-budget).
- `hostPath("~/...")` expands.

Earlier in 0.59.0:


- Keep using the path printed by a Conda or Pixi build after `grip update` and `grip gc`. A failed multi-output update also leaves the old lock's archives available offline. [What an update retains](fetchers.md#update-deliberately).
- Recovery no longer discards undo evidence just because it can see a user edit. It rechecks the edited file or symlink and syncs the required bytes and name first. A failed barrier leaves the journal for another attempt. [Which crash outcomes are covered](guarantees.md#what-has-to-survive-a-crash).
- [The leaf cleanup proof](guarantees.md#what-has-to-survive-a-crash) covers process death and modeled power loss during retirement. In particular, cleanup cannot leave a committed run's stale undo record behind without the marker that identifies it.
- `grip doctor` reports bad recovery evidence or an [unusable Deno](install.md#runtime-prerequisites) without repairing either. `grip check` reports missing or wrong-kind [task inputs](tasks.md#manual-tasks) without building packages or invoking the task.
- A missing local source no longer hides the other rows in `grip update --check`: the survey still exits 2 for an incomplete result and leaves the lock alone.

## 0.58.0 — Durable journal evidence

Before apply or rollback changes a journaled leaf, [the marker, entry and any required prior blob survive both modeled crash kinds](guarantees.md#what-has-to-survive-a-crash). Removing a required file or directory sync admits a counterexample. This strengthens what is proved; it does not change the journal format or promise that every recovery completes.

## 0.57.0 — Reliable previews and recovery

- [Initialize and adopt](workspaces.md) without losing track of the files you own. Init is retryable after a scaffold collision; adoption stops before generating files if it cannot inventory the target completely or represent a filename exactly.
- [`grip update --check`](fetchers.md#update-deliberately) leaves the lock and store unchanged during a Pixi survey. Missing signed bundles and missing local projections have different next steps. GC dry runs describe planned removals; rollback names unreadable history and labels preserved edits as warnings.
- [Diagnostic logs](runs.md#privacy-and-retention) are private. The newest 100 completed managed logs are kept; active logs and `latest` are protected. [Task history](tasks.md#archiving-task-history) is separate: inspect receipts without the checkout, see when a log was truncated, and archive completed pairs without discarding indeterminate work.
- The SDK catches more mistakes at declaration or emission time: invalid bindings, incompatible runtime package targets and layouts, conflicting file ownership and invalid service or ecosystem inputs. Tree filters use segment prefixes, not globs; artifact release tokens remain supported. No IR11 migration is required.

## 0.56.1 — Safer adoption cleanup

`grip adopt` distinguishes the files it created from the existing workspace it edited. After an interrupted copy, the cleanup list includes any partially written payload file, not files it never reached. See [guided adoption](adopting.md#guided-adoption) for how to abandon before applying.

## 0.56.0 — Typed artifact selectors and live task output

- Typed `artifact(output, selector)` references now expand locked version and platform tokens in exec arguments, command env/cwd and environment env, consistently across tasks, checks, hooks and scheduled commands. Package-subject `sourcePath` selectors use the subject's locked version.
- Every reference uses its own package's frozen source, with exact raw-tag or one-lowercase-`v` bare spelling. Literal arguments, environment values, working-directory paths and scripts remain literal.
- Plans include these selectors in text and JSON `resolved_paths`, without fetching or promising existence. Missing versions, unknown tokens and unsafe expanded paths fail with declaration provenance; canonical containment applies to cwd too.
- Retained hooks, launchers and portable bindings keep concrete selectors, and historical literal portable selectors are not reinterpreted. Attached file checks still allow only `sourcePath(".")`.
- Ordinary `grip task run` labels dependency steps and postcondition checks as they start and finish, and flushes stdout chunks immediately, including partial lines. Stdout remains unchanged for pipelines; progress uses stderr. Child stderr is captured per process and printed on completion; `--json` stays capture-only.
- Apply's live progress and separate check/hook blocks were already present in 0.54; verification output is captured per check/hook, not buffered across the whole apply.

## 0.55.0 — Locked-release payload paths

- Package command values, `artifactFile` selectors and `artifactTree` include/exclude segment prefixes accept the same version and platform tokens as GitHub release assets.
- Payload paths bind to the referenced package's resolved/locked source; lock-only updates can move commands and file/tree consumers without editing declarations. Raw tags are preserved, and `{version.bare}` strips exactly one leading lowercase `v`.
- Plans show expanded paths before package or artifact realization without fetching payloads; JSON plans include `resolved_paths`. Missing required versions, unsupported tokens and unsafe expanded relative paths fail with declaration provenance.
- Command/environment `artifact` selectors and package-check `sourcePath` selectors did not expand in this release; that gap is addressed in 0.56.0.

## 0.54.0 — The whole apply, proved

- Changing only the case of a file name on a case-insensitive filesystem (WSL's `/mnt/c`, macOS) no longer deletes the file during `apply` or `rollback`; two spellings that resolve to the same object are one destination.
- Each post-activation hook now re-checks the selected generation before launch; if an earlier hook switched generations, the remaining hooks in the batch do not run.
- `grip apply` streams progress as it works, and each check or hook prints one separated block with its output under a gutter and a pass/fail line; `--verbose` shows passing output in full. Piped and `NO_COLOR` output has no colour codes.
- `apply` and `rollback` re-check each destination just before writing it and refuse a change they detect. An outside write can still race the operation after that re-check.
- Release-archive targets no longer need `abi`: it is read from the executable. Conda environments use conda-forge's host platform libraries (X11, GL, ALSA) as conda-forge expects; `strict: true` refuses them.
- The release gate exercises the complete workspace examples in these docs. Conda, Pixi and Docker examples are evaluated, checked and planned, not applied by that gate.
- `grip apply`, managed blocks, garbage collection, the journal run, activation and `grip update`'s lock decision now run from `gripsack-kernel` and are proved in Lean: 579 theorems. See [how gripsack stays safe](guarantees.md).

## 0.53.0 — Proved ownership and rollback

- `rollback` restores exactly what the target generation recorded (bytes and mode, or link target), from bytes gripsack retained, or refuses before switching. It used to guess a missing mode, re-render old templates, skip a destination it could not restore and still switch, and write a shell profile into a pre-0.22 generation; all four are fixed.
- `apply` no longer re-points a gripsack-managed symlink you replaced with your own file; it stops and names it, and `--take-over` absorbs it. A link you made into gripsack's store is no longer treated as gripsack's.
- `install.sh` and `grip self-update` work again: they verify the published SHA-256 and install atomically, with no GitHub CLI, Python or signed manifest.
- Crash recovery refuses by name, instead of wedging, when a destination became a directory, FIFO, socket or device; `grip doctor` shows the pending journal.
- The recover machine, the per-file ownership decision and the rollback machine now run from `gripsack-kernel` and are proved in Lean: 157 theorems. See [how gripsack stays safe](guarantees.md).

## 0.52.0 — Verified foundation, phase one

A foundation release: no command or workspace authoring changes.

- Commit classification after a crash, garbage-collection admission and pruning, and journal record publication now run from `gripsack-kernel`, a dependency-free crate whose Rust is translated to Lean 4 and proved there: 34 theorems, standard axioms only, each calibrated against deliberately broken variants. Behaviour is unchanged; the proofs cover the exact code that ships. See [how gripsack stays safe](guarantees.md).
- Release assets no longer include the release-evidence JSON, runtime-evidence JSON or qualification bundle. The core tarball, Conda helper, SDK tarball, checksums and `install.sh` are unchanged in form.
- Internally, a release is now local qualification of the exact source plus one script that publishes the same bytes. The committed evidence logs and receipt checkers are gone.

## 0.51.0 — Native workspaces

- Literal `bash` template blocks with a pinned interpreter, typed environment bindings and strict shell options; JavaScript interpolation into shell text is rejected. See [tasks](tasks.md#literal-bash-bodies).
- [Docker Engine services](services.md): digest-pinned images, loopback ports, retained named volumes, health commands and dependency ordering. Tasks can require healthy services without starting them.
- [Scheduled tasks](schedules.md) on systemd user managers, registered by profile application and sharing the manual task runner, locks and logs.
- [Offline semantic review](review.md): snapshots, generation diffs, configuration views and private saved plans that refuse to apply when their bindings go stale.
- [Signed package bundles](sharing.md) with complete dependency closures and OCI registry transport; recipients select imported content from their own workspace.
- Conda reconstruction from original archives and explicitly hash-pinned wheels, including wheel records from an imported Pixi lock.
- Removed: macOS/Homebrew authoring and the BuildKit source-build and image backend.

## 0.50.0 — One workspace

- One authoring surface: `gripsack.ts` describes packages, environments, profiles, tasks and more, through `@gripsack/core`.
- `grip init` scaffolds a workspace; `grip adopt` brings an existing configuration directory into one.
- Removed the legacy module DSL and macOS/Lima backends. Linux x86_64 and WSL2 is the target.
- `store-verify` audits retained native packages and environments.
