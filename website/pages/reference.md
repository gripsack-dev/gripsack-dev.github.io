# Reference

Every table of `gripsack.toml` and every `grip` command. The examples on this page are cut from one complete file.

## The file

`gripsack.toml` sits at the root of a repository, which is the workspace. `gripsack.lock` beside it records the resolved versions and hashes. Commit both.

The file is data. There are no includes, conditions, loops or variables, and the only substitution is the [release selectors](#release-selectors) such as `{version}`. Unknown keys, duplicate names and references to something undeclared are errors: `grip check` reports them with the line in the file.

| Table | Holds |
|---|---|
| `schema_version` | Always `1` |
| `[workspace]` | Name, lockfile, capture exclusions, settings |
| `[targets.NAME]` | A platform that packages and environments refer to |
| `[host_runtimes.NAME]` | Host library directories a dynamically linked package may use |
| `[requirements.NAME]` | The libc and kernel a Conda solve assumes |
| `[package_defaults]` | The target and layout of packages that name neither |
| `[packages.NAME]` | A pinned tool |
| `[environments.NAME]` | Packages and variables for one process |
| `[hooks.NAME]` | A script run when a profile is applied |
| `[profiles.NAME]` | Command links, files and hooks deployed to your home directory |

## Workspace

{{toml reference.toml: top, workspace, workspace.capture, workspace.settings}}

| Key | Meaning |
|---|---|
| `name` | A label for this workspace |
| `path_base` | What relative paths in the file are relative to: the workspace root |
| `lockfile` | Where pins are written |
| `capture.exclude` | Paths left out when Gripsack reads the repository. Entries are literal subtrees or globs (`*`, `?`, `**`) |
| `settings.keep_generations` | How many generations `grip gc` keeps. Unlimited when absent |

Download and archive limits are also settings. The [operations notes]({{wiki}}/Operations) list them.

## Targets and requirements

{{toml reference.toml: targets.linux, targets.gnu, host_runtimes.gnu, requirements.glibc, package_defaults}}

A **target** names an operating system and architecture, and optionally an ABI. A static binary needs no ABI. A dynamically linked package names a GNU target and a **host runtime**: the directories it may load host libraries from. Those directories are trusted input from the machine, so list only ones you control.

A **requirement** is the libc and kernel baseline a Conda solve assumes. It is checked again on every machine that runs the result.

`package_defaults` supplies a target and a layout to packages that omit them. Nothing else is inherited or merged.

## Packages

A package is a source plus the commands it provides. Nothing is installed into a global prefix: environments and profiles select packages by name.

| Key | Meaning |
|---|---|
| `source` | `github_release`, `git` or `conda_environment` |
| `commands` | Command name to path inside the package. `{}` for a package that only supplies files |
| `target` | A name from `[targets]` |
| `layout` | `relocatable` for an archive that runs from where it is unpacked, `prefix_materialized` for a Conda prefix |
| `archive_root` | `single_directory` when the archive wraps everything in one top-level directory. Paths are then relative to that directory |
| `host_runtime` | A name from `[host_runtimes]`, for dynamically linked packages |

### GitHub release

{{toml reference.toml: packages.bat, packages.nvim}}

`repo` and `asset` select a release file. `grip update` resolves the newest release, verifies the download and records its tag and SHA-256 in the lock.

### Release selectors

`asset`, the values of `commands`, and the `path` and `include` of [artifact sources](#files) may contain selectors. They are filled in from that package's own entry in the lock, never from the network.

| Selector | Value |
|---|---|
| `{version}` | The locked tag, exactly as published |
| `{version.bare}` | The tag without one leading `v` |
| `{os}`, `{arch}` | `linux`, `x86_64` |
| `{arch.go}`, `{arch.x64}` | `amd64`, `x64` |
| `{target}` | `x86_64-unknown-linux-musl` |

### Git

{{toml reference.toml: packages.tpm}}

`rev` is a commit. The package is the checked-out tree.

### Conda

{{toml reference.toml: packages.tools}}

One solve for the whole environment, transitive dependencies included. Version constraints are Conda match specifications: `"*"`, `"3.13.*"`, `">=1.2,<2"`. The lock fixes every archive in the closure. Package install scripts are never run.

<!-- TODO(0.7): the scope table in gripsack-dev/gripsack#455 also keeps tarball, local-file and
     frozen Pixi-lock sources. Document their keys here once the 0.7 reader names them. -->

## Environments

{{toml reference.toml: environments.dev}}

| Key | Meaning |
|---|---|
| `packages` | Packages whose commands are on the path inside the environment |
| `target` | A name from `[targets]` |
| `env` | Variables set for the process. Values are literal strings |

```sh
grip run dev -- pytest -q
grip shell dev
```

Both start in your current directory. Nothing is deployed and no generation is made.

## Hooks

A hook is a script that runs when a profile is applied. Its body is an ordinary file in the repository, read as bytes: reading `gripsack.toml` never executes anything.

{{toml reference.toml: hooks.bat-cache, profiles.home}}

{{file hooks/bat-cache.bash}}

| Key | Meaning |
|---|---|
| `trigger` | `post_link` runs after the new generation is current. `on_remove` runs when the hook leaves the profile |
| `interpreter` | The package command that runs the body |
| `options` | Arguments passed to the interpreter before the body |
| `body_file` | Path of the script in the repository |
| `env` | Variables for the script. Each value is a typed reference to a path inside a package |

A profile runs the hooks it lists. Hooks run after the change is committed, so a failing hook is reported and does not undo the generation. A hook can run again after an interruption: write it so that running twice is harmless. `grip plan` shows hook bodies that are new since the last apply.

## Profiles

A profile is what lands in your home directory. `grip plan NAME` and `grip apply NAME` act on that profile alone.

### Command links

{{toml reference.toml: profiles.home.command_links}}

Every command of the listed packages becomes a symlink in `directory`, pointing straight at the pinned executable. Add that directory to your `PATH` yourself.

### Files

{{toml reference.toml: profiles.home.files}}

| `source.kind` | Selects |
|---|---|
| `repo_file` | One file in the repository, by `path` |
| `repo_tree` | A directory in the repository. Each file under it is owned separately |
| `artifact_file` | One file inside a `package`, by `path` |
| `artifact_tree` | Part of a package. `include` lists path prefixes, not globs |

| `ownership` | The destination is | Use it for |
|---|---|---|
| `symlink` | A link to read-only content in the store | Configuration the application only reads |
| `tracked_copy` | A real file. Later edits are detected and kept | Files the application rewrites |
| `managed_block` | One section of a file, between markers named by `marker` | Shared files such as `~/.bashrc` |

A `destination` is an absolute path or starts with `~/`, and lies outside the repository. Two entries may not claim the same destination, except managed blocks with different markers.

Gripsack writes a destination only when it is absent or still holds what Gripsack last put there. A tracked copy you have edited is left alone. A file Gripsack never wrote is refused unless you pass `--take-over`.

## Commands

| Command | What it does |
|---|---|
| `grip init [DIR]` | Write a starter `gripsack.toml` |
| `grip check` | Validate the file. Changes nothing |
| `grip update [PACKAGE...]` | Resolve sources and write `gripsack.lock`. With names, only those packages move |
| `grip update --check` | Report what would move. Exit status 0 means current, 1 means changes, 2 means it could not finish |
| `grip plan [PROFILE...]` | List every change an apply would make |
| `grip apply [PROFILE...]` | Fetch what is missing, deploy the profiles and make a generation |
| `grip run ENV -- COMMAND` | Run one command in an environment |
| `grip shell ENV` | Open a shell in an environment |
| `grip generations` | List the generations kept on disk |
| `grip rollback [N]` | Return to the previous generation, or to generation N |
| `grip gc [--dry-run]` | Delete what no kept generation needs |
| `grip adopt PATH` | Bring an existing file or directory into the workspace, then stop for review |
| `grip why-owns PATH` | Say which profile owns a deployed path |
| `grip store-verify [--repair]` | Re-hash everything kept in the store. With `--repair`, remove what is corrupt so the next apply fetches it again |
| `grip doctor` | Check the installation and its state |
| `grip self-update [--check]` | Replace `grip` with the latest release |

| Option | Applies to | Meaning |
|---|---|---|
| `--repo PATH` | Commands that read a workspace | Use the workspace at PATH. The default is the current directory |
| `--take-over` | `plan`, `apply` | Replace files at the selected destinations that Gripsack did not write |
| `--yes`, `-y` | Every command | Answer confirmations, for scripts and CI |

`grip COMMAND --help` lists every option of the installed version.

## State

| Path | Holds |
|---|---|
| `gripsack.toml`, `gripsack.lock` | What you want and the exact versions. In your repository |
| `~/.local/share/gripsack` | The store, generations and journals. `GRIPSACK_HOME` or `XDG_DATA_HOME` move it |

The state directory is not a cache. Do not delete parts of it by hand: `grip gc` reclaims space, and journals are what recovery reads after an interrupted apply.

Set `GITHUB_TOKEN` or `GH_TOKEN` if you track more than a few GitHub releases, because anonymous API requests are limited to 60 per hour. `HTTPS_PROXY`, `NO_PROXY` and `SSL_CERT_FILE` are honored. The [operations notes]({{wiki}}/Operations) cover logs, limits and recovery.
