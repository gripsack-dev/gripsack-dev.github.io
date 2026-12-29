# Outside Gripsack

Gripsack pins tools, opens environments and places files. It does not run containers, schedule jobs, run tasks, install PyPI packages or evaluate code. Those needs did not go away: each one already has a tool that does it properly. Gripsack's part is to pin that tool and put its files in place, reversibly, like any other file.

## Services with Compose

For a project database, keep `compose.yaml` in the project and run Docker Compose. There is nothing to declare.

For a service that belongs to your machine and not to one project, put the file under `home/` in your home workspace. There is still nothing to declare: it is linked to the same path under `~`.

{{file outside/home/.config/stacks/postgres/compose.yaml}}

```sh
grip apply
docker compose -f ~/.config/stacks/postgres/compose.yaml up -d --wait
docker compose -f ~/.config/stacks/postgres/compose.yaml down     # keeps the volume
```

Pin the image by digest and bind ports to `127.0.0.1`, as above. Gripsack does not start or stop containers, and rolling back a generation restores the file, not the database.

## Scheduled jobs with systemd

A timer is two unit files in `~/.config/systemd/user`. Deploy them as copies, so that systemd sees real files and not links, and enable the timer in a hook:

{{toml outside/schedule.toml}}

{{file outside/home/.config/systemd/user/backup.service}}

{{file outside/home/.config/systemd/user/backup.timer}}

{{file outside/hooks/enable-timers.sh}}

`ExecStart` names a command that Gripsack links into `~/.local/bin`, so the job runs the pinned tool. The hook starts with `#!/bin/sh`, so it runs with the machine's own shell, and it is harmless to run twice. Check on the timer with `systemctl --user list-timers`. Before you take the units out of your home workspace, run `systemctl --user disable --now backup.timer`.

This needs a systemd user session. In WSL2, enable systemd in `/etc/wsl.conf`.

## Tasks with just or make

Recipes live in a `justfile` or a `Makefile` in the project. Run them inside the project environment so that they use the pinned tools. `just` itself is one of those tools:

{{toml project/gripsack.toml: tools}}

{{file project/justfile}}

```sh
grip run -- just check
```

Ordering, dependencies between recipes and arguments are the runner's job, and it already does them well.

The same pattern checks your dotfiles. Gripsack places a configuration file and does not judge it, so validate it before you commit: a `check` recipe that runs each application's own checker through `grip run`, by hand or as a Git pre-commit hook. [Validating configs]({{wiki}}/Validating-configs) on the wiki has the recipes.

## PyPI packages with uv

Gripsack pins the interpreter, and `uv` or `pip` installs from PyPI inside the environment. `uv` is a tool like any other, and its own `uv.lock` pins the packages:

{{toml outside/pypi.toml}}

```sh
grip run -- uv sync
grip run -- uv run pytest
```

Libraries that exist as Conda packages can instead go in the interpreter's `with`, where they are solved together with it and pinned in `gripsack.lock`.

## Linting configuration with deburr

Gripsack places your configuration files but does not read them. To catch a mistyped key, or a setting the tool's version on that machine doesn't understand, before you apply, use [deburr](https://deburr-dev.github.io/), an offline linter for dotfiles. Pin it like any other tool:

{{toml outside/deburr.toml}}

deburr reads the plan Gripsack already publishes (`grip plan --json`), so it sees each file at its destination: a `home.NAME/` layer and a `[files]` entry included. It reports each finding at the file in your workspace:

```sh
plan=$(mktemp)
grip lock --check &&
grip plan work --json --locked > "$plan" &&
grip run -- deburr check --layout gripsack=work --gripsack-plan "$plan" .
rm -f "$plan"
```

It exits 1 when it finds something, so the same lines work in CI or in a `just check` before `grip apply`. Gripsack itself learns nothing about linting. See deburr's [getting started](https://deburr-dev.github.io/getting-started.html).

## Generated configuration

`gripsack.toml` has no conditions, loops or variables. Machines that differ are [layers in the file](/start.html#several-machines). When a file gets repetitive, write it with a program, in any language. You run the generator and commit its output. Gripsack only ever reads the result.

{{file outside/generate.py}}

```sh
python3 generate.py > gripsack.toml
grip check
```

In CI, `python3 generate.py | diff - gripsack.toml` catches a file that was edited without its generator.

## Everything else

| Need | Use | Gripsack's part |
|---|---|---|
| A wrapper around a command | A script under `home/.local/bin/` | Links it |
| A program installed outside Gripsack, such as a vendor's `clangd` | `{ symlink = "/opt/…" }` in [`[files]`](/reference.html#files) | Links to it and rolls the link back. Never reads the target |
| Settings merged into a file the application rewrites | A hook that merges them, with [`inputs`](/reference.html#hooks) declaring its dependencies | Runs it again when any declared input changes |
| Secrets | `age`, `sops`, `pass` or a vault, called from a hook | Runs the hook. No secret enters the repository or the store |
| A package index for uv, pip, npm or cargo | The tool's own configuration file, under `home/` or [`home.NAME/`](/start.html#several-machines) | Links it |
| System packages, anything that needs root | Your distribution | Nothing |
| Validating a configuration file | The application's own checker, [before you commit]({{wiki}}/Validating-configs) | Nothing. File checks are gone |
| Sharing an environment | The repository and its lock | The lock reproduces it |
| Reviewing a change | `grip plan`, and `git diff` on the file and the lock | Prints the plan |

Releases before 1.0 did some of this themselves, with `grip up`, `grip jobs`, `grip task`, `grip package`, configuration linters, fetch plugins and a TypeScript SDK. All of that is gone. Gripsack 1.0 does not read the configuration or the state of earlier releases. [Coming from 0.6x]({{wiki}}/Migrating-to-1.0) explains how to start fresh.
