# Get started

From an empty directory to tools on your path, an environment for a project and a deployed profile you can roll back. Gripsack runs on Linux x86_64 and in WSL2.

## Install

{{#development}}
Gripsack 0.7.0 is not released yet, so the rest of this page describes how it will work. The installer below currently installs {{released}}, which is configured with `gripsack.ts` and does not read `gripsack.toml`.
{{/development}}

```sh
curl -fsSL https://gripsack.dev/install.sh | sh
grip --version
```

The script downloads the latest release, checks it against the published SHA-256 and puts `grip` in `~/.local/bin`. Set `GRIPSACK_BIN` to use another directory, or name a release with `sh -s -- --version X.Y.Z`. Releases are not signed: the checksum detects a corrupt download, not a replaced one.

Later, `grip self-update` replaces the binary in place.

## A first profile

A workspace is a directory with a `gripsack.toml` at its root. Keeping it in Git is a good idea. `grip init my-env` writes a starter, or begin with this:

{{toml gripsack.toml: top, workspace, profiles.home.files#3}}

Create `shell/bashrc.sh` next to it with a line you want in every shell, for example `export EDITOR=nvim`. Then:

```sh
grip check         # validate the file; changes nothing
grip plan home     # list what would change
grip apply home    # make the change: generation 1
```

A managed block owns only the lines between its two markers. The rest of `~/.bashrc` stays yours, and applying twice changes nothing.

## Add a tool

A package names where a tool comes from and which commands it provides. `command_links` puts those commands in a directory on your path.

{{toml gripsack.toml: targets.linux, package_defaults, packages.ripgrep, profiles.home.command_links}}

```sh
grip update        # resolve the release and write gripsack.lock
grip plan home
grip apply home
rg --version
```

`asset` is the name of the release file. `{version}` is filled in from the lock, so the declaration does not change when the tool does. Commit `gripsack.lock`: it is the only place versions live.

Run `grip update` again whenever you want newer releases, `grip update ripgrep` to move one package, or `grip update --check` to see what would move.

## Add an environment

Some tools should not be on your path all the time. An environment gives them to one command or one shell.

{{toml gripsack.toml: requirements.glibc, packages.python, environments.dev}}

```sh
grip update python
grip run dev -- pytest -q     # one command
grip shell dev                # or an interactive shell
```

Both start in the directory you call them from. To use the environment from another project, point at the workspace:

```sh
cd ~/src/project
grip run --repo ~/my-env dev -- pytest -q
```

## Go back

Every apply is a generation, kept on disk.

```sh
grip generations   # list them
grip rollback      # return to the previous one
grip gc            # delete what no kept generation needs
```

Rollback restores files and command links from retained bytes. If you edited a tracked copy after it was deployed, apply and rollback both leave your edit alone and tell you so.

## Files you already have

If something already exists at a destination and Gripsack did not put it there, `grip plan` says so and `grip apply` refuses. You have two ways forward:

```sh
grip adopt ~/.config/helix          # bring an existing path into the workspace, then review
grip plan home --take-over          # or: see what replacing the existing file would do
grip apply home --take-over
```

Keep a backup of anything irreplaceable while you are getting started. Gripsack is alpha software.

## The whole file

Everything above, in one place:

{{toml gripsack.toml}}

## Where next

- The [reference](/reference.html) lists every table in `gripsack.toml` and every command.
- [Outside Gripsack](/outside.html) shows services, scheduled jobs and tasks with Compose, systemd and `just`.
- The [FAQ]({{wiki}}/FAQ) and [operations notes]({{wiki}}/Operations) are on the wiki.
