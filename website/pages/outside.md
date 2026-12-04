# Outside Gripsack

Gripsack 0.7 pins tools, runs environments and owns files. It no longer runs containers, schedules jobs, executes task graphs or evaluates code. Those needs did not go away: each one already has a tool that does it properly. Gripsack's part is to put that tool's files in place, pinned and reversible, like any other file.

## Services with Compose

For a project database, keep `compose.yaml` in the project and run Docker Compose. There is nothing to declare.

For a service that belongs to your machine and not to one project, deploy the file with your profile:

{{toml outside/compose.toml}}

{{file outside/compose.yaml}}

```sh
grip apply home
docker compose -f ~/.config/stacks/postgres/compose.yaml up -d --wait
docker compose -f ~/.config/stacks/postgres/compose.yaml down     # keeps the volume
```

Pin the image by digest and bind ports to `127.0.0.1`, as above. Gripsack does not start or stop containers, and rolling back a generation restores the file, not the database.

## Scheduled jobs with systemd

A timer is two unit files in `~/.config/systemd/user`. Deploy them as tracked copies, so that systemd sees real files and not links into the store, and enable the timer by hand or in a hook:

{{toml outside/schedule.toml}}

{{file outside/backup.service}}

{{file outside/backup.timer}}

{{file outside/enable-timers.bash}}

`ExecStart` names a command link the profile already deploys, so the job runs the pinned tool. Check on it with `systemctl --user list-timers`. Before you take the units out of the profile, run `systemctl --user disable --now backup.timer`.

This needs a systemd user session. In WSL2, enable systemd in `/etc/wsl.conf`.

## Tasks with just or make

Recipes live in a `justfile` or a `Makefile` in the project. Run them inside an environment so that they use the pinned tools. `just` itself can be one of those tools:

{{toml outside/recipes.toml}}

{{file outside/justfile}}

```sh
grip run dev -- just check
```

Ordering, dependencies between recipes and arguments are the runner's job, and it already does them well.

## Generated configuration

`gripsack.toml` has no loops or conditions. When a file gets repetitive, write it with a program, in any language. You run the generator and commit its output. Gripsack only ever reads the result.

{{file outside/generate.py}}

```sh
python3 generate.py > gripsack.toml
grip check
```

In CI, `python3 generate.py | diff - gripsack.toml` catches a file that was edited without its generator.

For machines that differ, the simplest generator is none at all: declare one profile per machine and apply it by name, as in `grip apply laptop`.

## Everything else that left

| Before 0.7 | Now |
|---|---|
| Configuration linters (`griplint`) | Run the tool's own checker in a recipe or in CI before `grip apply` |
| Package sharing (`grip package`) | Share the repository. `gripsack.lock` gives the other machine the same versions |
| `grip snapshot`, `grip diff`, saved plans | `grip plan` is the review. `git diff` shows what changed in the file and the lock |
| Fetch plugins | A GitHub release, a Git revision or a Conda package |
| Probes, `when`, `hasTag` | One profile per machine, or a generator |
| `gripsack.ts` and the TypeScript SDK | `gripsack.toml` |

Gripsack 0.7 does not read the configuration or the state of earlier releases. [Coming from 0.6x]({{wiki}}/Migrating-to-0.7) explains how to start fresh.
