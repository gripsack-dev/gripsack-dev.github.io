# Get started

One walk from nothing to a home directory you can roll back, a project anyone can reproduce and one repository for all your machines. Gripsack runs on Linux x86_64 and in WSL2.

## Install

{{#development}}
Gripsack 1.0.0 is not released yet, so this page describes how it will work. The installer below currently installs {{released}}, which is configured with `gripsack.ts` and does not read `gripsack.toml`. Terminal output on this page is illustrative: it follows the [accepted design]({{rfc}}), and versions, file names and wording will differ.

To run 1.0 today, install the release candidate by hand: [Try 1.0 rc.1](/candidate.html). It promises nothing, so use it with a scratch `GRIPSACK_HOME` and do not commit its lock.
{{/development}}

```sh
curl -fsSL https://gripsack.dev/install.sh | sh
grip --version
```

The script downloads the latest release, checks it against the published SHA-256 and puts `grip` in `~/.local/bin`. Set `GRIPSACK_BIN` to use another directory, or name a release with `sh -s -- --version X.Y.Z`. Releases are not signed: the checksum detects a corrupt download, not a replaced one.

Later, `grip self-update` replaces the binary in place.

## Make a home

Your home is described by one directory, usually your dotfiles repository. Create it, or use the one you have:

```console
$ mkdir ~/dotfiles && cd ~/dotfiles && git init
$ grip init --home
     Created gripsack.toml
      Linked ~/.config/gripsack → ~/dotfiles
```

Gripsack looks for your home in `~/.config/gripsack`, and `grip init --home` makes that a link to the directory you are in. There is exactly one home, so the commands that change it (`plan`, `apply`, `rollback`) work from any directory.

## Add tools

Open `gripsack.toml` and name the tools you want on your `PATH`, one per line:

{{toml dotfiles/gripsack.toml: tools, env}}

That is all you write. There is no version, platform, archive name or list of commands, because Gripsack can find those out. It does so once, when it locks:

```console
$ grip lock
    Locking 3 tools
     Locked ripgrep 14.1.1 (ripgrep-14.1.1-x86_64-unknown-linux-musl.tar.gz)   rg
     Locked nvim v0.11.5 (nvim-linux-x86_64.tar.gz)   nvim
     Locked python 3.13.1 (conda-forge, 22 packages)   python, python3
$ git add gripsack.toml gripsack.lock
```

For each tool it picked the release file for Linux x86_64, found the commands inside and read what the binary needs from the machine. All of it is now in `gripsack.lock`, with the URL and SHA-256 of every download. From here on only the lock is used: nothing is guessed again, and no version changes until [you update](#update).

You rarely need to run `grip lock` yourself. Any command that needs the lock completes it first, as `cargo build` does, and touches no pin that is already there.

### When Gripsack cannot decide

If a release has several files that fit, Gripsack does not guess. It stops, shows them and tells you the line to write:

```text
error[E0211]: 3 release assets of `fish` fit linux x86_64 and none is preferred
 --> gripsack.toml:2:8
  |
2 | fish = "github:fish-shell/fish-shell"
  |        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  = candidates: fish-4.2.0-linux-x86_64.tar.xz, fish-static-amd64-4.2.0.tar.xz,
                fish-4.2.0-x86_64.pkg.tar.zst
  = help: choose one:
    fish = { github = "fish-shell/fish-shell", asset = "fish-static-amd64-*.tar.xz" }
```

Every error looks like this: a code, the line in your file and what to do about it. The reference explains [how a release file is chosen](/reference.html#choosing-a-release-file).

## Bring your dotfiles

Put your configuration files under `home/`, at the path they should have under `~`:

```text
~/dotfiles
├── gripsack.toml
├── gripsack.lock
└── home
    ├── .bashrc                   a block inside ~/.bashrc
    └── .config
        ├── git
        │   └── config            ~/.config/git/config, as a copy
        └── nvim
            ├── init.lua          ~/.config/nvim/init.lua, as a link
            └── lua
                └── plugins.lua   ~/.config/nvim/lua/plugins.lua, as a link
```

Every file under `home/` is linked to the same path in your home directory, without a line in `gripsack.toml`. You only write down the exceptions:

{{toml dotfiles/gripsack.toml: files}}

| Mode | What appears in your home | Use it for |
|---|---|---|
| `link`, the default | A link to read-only content. It always shows the current generation | Configuration an application only reads |
| `copy` | A real file. If you or an application change it later, Gripsack notices and keeps the change | Files an application rewrites, such as Git's own configuration |
| `block` | A marked section inside a file that stays yours | `~/.bashrc`, `~/.profile` |

Here `home/.bashrc` holds only the lines Gripsack should own. The rest of your `~/.bashrc` is never touched:

{{file dotfiles/home/.bashrc}}

The second line is how the variables of `[env]` reach your shell. (From 1.2, one line of shell activation does this for you.)

If you already have a `~/.config/git/config`, copy it into `home/.config/git/` now. A file that already has the same content as its source is simply taken into management, and nothing is overwritten.

## Plan, then apply

`grip plan` shows what would change in your home directory. It changes nothing:

```console
$ grip plan
Generation 1, from ~/dotfiles. This is a preview; nothing has changed.

Tools
  + ripgrep 14.1.1    ripgrep-14.1.1-x86_64-unknown-linux-musl.tar.gz
  + nvim v0.11.5      nvim-linux-x86_64.tar.gz
  + python 3.13.1     conda-forge, 22 packages

Commands in ~/.local/bin
  + rg   nvim   python   python3

Files
  + link    ~/.config/nvim/init.lua
  + link    ~/.config/nvim/lua/plugins.lua
  + copy    ~/.config/git/config        the file already there has the same content
  + block   ~/.bashrc                   3 lines between markers; the rest stays yours

Variables
  + EDITOR

8 destinations to add, none to change or remove, none refused.
```

`grip plan --check` asks the same question for a script: it exits 1 unless an apply would do nothing.

`grip apply` makes exactly that change:

```console
$ grip apply
    Fetching ripgrep 14.1.1, nvim v0.11.5, python 3.13.1
      Staged generation 1: 8 destinations checked, none foreign
   Committed generation 1 is current
   Converged 6 links, 1 copy, 1 block
$ rg --version
ripgrep 14.1.1
$ readlink ~/.local/bin/rg
/home/you/.local/share/gripsack/current/bin/rg
```

Apply works in three steps. It first downloads and prepares everything and checks every destination, without touching your home directory; if something is in the way it stops here. Then it switches one pointer, `current`, to the new generation. Last, it brings your home directory in line: new links, copies and blocks.

Each command is a plain link to the pinned executable, with nothing in between, and each link goes through `current`. That is why the next section is short.

Applying again does nothing, because nothing differs:

```console
$ grip apply
    Finished generation 1 is current; nothing to do
```

## Change something, and go back

Linked files are read-only, so you edit the source in your repository and apply:

```console
$ nvim home/.config/nvim/init.lua
$ grip apply
      Staged generation 2: 8 destinations checked, none foreign
   Committed generation 2 is current
   Converged nothing to write: the changed file is a link
$ grip generations
  1   2026-12-04 09:12   3 tools, 8 destinations
* 2   2026-12-04 09:40   3 tools, 8 destinations
```

The editor configuration changed, and yet nothing was written in your home directory: `~/.config/nvim/init.lua` still points to the same place, and that place now shows generation 2.

If the new configuration is a mistake, go back:

```console
$ grip rollback
   Committed generation 1 is current
   Converged nothing to write
```

Every linked file and every command switches at the same moment, and nothing is downloaded. `grip rollback 1` goes to a generation by number. Gripsack keeps the last five generations (`[home] keep_generations` changes that), and `grip gc` deletes what no kept generation needs.

Rollback restores what Gripsack manages. It does not undo what a hook did or what a program you ran did.

{{#development}}
`grip generations` and `grip gc` are not in [1.0 rc.1](/candidate.html) yet; they come in a later candidate.
{{/development}}

## Files that are already there

Gripsack writes a destination only when nothing is there, when what is there is its own earlier work, or when it already has the same content. Anything else is yours, and the plan says so:

```console
$ grip plan
Generation 2, from ~/dotfiles. This is a preview; nothing has changed.

Files
  ! link    ~/.config/starship.toml     a different file is there, not Gripsack's

1 destination refused. grip apply will stop before it changes anything. Either
  keep yours      cp ~/.config/starship.toml home/.config/starship.toml
  use the source  grip apply --take-over ~/.config/starship.toml
```

With `--take-over` the file from your repository wins, and your old version is not deleted: Gripsack keeps it, and puts it back if you roll back past this point or stop managing the path. (From 1.1, `grip adopt PATH` does the `cp` for you.)

The same care applies later. If you edit a `copy` after it was deployed, apply and rollback leave your edit alone and tell you. Keep a backup of anything irreplaceable while you are getting started all the same. Gripsack is alpha software.

## A project

The same file, at the root of any repository, describes the tools of that project:

{{toml project/gripsack.toml}}

```console
$ cd ~/src/api
$ grip shell
    Locking 3 tools
     Locked python 3.13.1 (conda-forge, 31 packages)   python, python3
     Locked ruff 0.14.2 (ruff-x86_64-unknown-linux-musl.tar.gz)   ruff
     Locked just 1.43.0 (just-1.43.0-x86_64-unknown-linux-musl.tar.gz)   just
$ ruff --version               # inside the project shell
ruff 0.14.2
$ rg --version                 # your home tools are still here
ripgrep 14.1.1
$ exit
$ grip run -- just test        # one command, from any subdirectory
$ git add gripsack.toml gripsack.lock
```

`grip` finds the file by walking up from the current directory, as Cargo does. Inside the shell, the project's commands come first on the `PATH` and everything you had before follows, so a project tool shadows a home tool of the same name and your other home tools stay available.

The shell knows where it is. `grip shell` sets `GRIPSACK_SHELL` to the project's directory name, here `api` (`api:cpp` after `grip shell -e cpp`), and `GRIPSACK_ROOT` to the project's root. Gripsack leaves your prompt alone, so show the name there yourself. With [Starship](https://starship.rs) that is three lines:

{{file dotfiles/home/.config/starship.toml}}

A project never writes to your home directory. There is no plan and no generation, because there is nothing to undo: leave the shell and the tools are gone from your `PATH`. A colleague who clones the repository and runs `grip shell` gets the same bytes, because the lock names them. In CI, `grip run --locked -- just test` fails instead of changing the lock.

`python` here is one Conda solve: `with` adds libraries to the same prefix, so `import numpy` works. Extra tools for some of the work go in a named environment, used with `grip shell -e NAME`. Both are in the [reference](/reference.html#tools).

## Update

Versions live only in the lock, and they move only when you say so:

```console
$ grip update --check          # what would move? exit status 1 if anything
ripgrep 14.1.1 → 15.1.0   ripgrep-15.1.0-x86_64-unknown-linux-musl.tar.gz
nvim v0.11.5 → v0.11.6    nvim-linux-x86_64.tar.gz
$ grip update ripgrep          # move one pin; without a name, all of them
ripgrep 14.1.1 → 15.1.0   ripgrep-15.1.0-x86_64-unknown-linux-musl.tar.gz
$ git diff --stat
 gripsack.lock | 6 +++---
```

In a project that is the whole update: the next `grip shell` uses the new pin. At home, `grip plan` shows the new version and `grip apply` makes it generation 3. If the new release misbehaves, `grip rollback` brings the old one back while you decide what to do with the lock.

To hold a tool back, add a version to its line, such as `"github:BurntSushi/ripgrep@14"`. The lock then never moves past 14.

## Several machines

One repository serves every machine you have: mostly the same, slightly different. A machine is an environment you apply. The top-level tables and `home/` are what every machine gets, and each named environment is a layer on top:

{{toml machines/gripsack.toml}}

```text
~/dotfiles
├── gripsack.toml
├── gripsack.lock                 one lock, for every machine
├── install.sh                    sets up a new machine
├── hooks
│   └── work-secrets.sh
├── home                          every machine
│   ├── .bashrc                   sources ~/.config/shell/rc.d/*.sh
│   └── .config
│       └── git
│           └── config
└── home.work                     laid over home/ where work is a layer
    └── .config
        ├── git
        │   └── config            replaces the one above, and is still a copy
        ├── shell
        │   └── rc.d
        │       └── 50-work.sh    the lines only work needs
        └── uv
            └── uv.toml           a corporate package index
```

You name the machine's environment once. After that a plain `grip apply` stays on it:

```sh
grip apply work        # the work laptop: the default, then work
grip apply             # later, on that laptop: still work
grip plan vm           # from the laptop: what the VM would get
grip apply default     # back to the default alone
```

- **Layers.** `extends` gives the order: the default, then the list as written, then the environment itself. So `vm` is the default, then `work`, then `vm`. A later layer wins by key: a variable by its name, a file by its path. Layers add or replace and never remove, and they are one level deep.
- **Files.** `home.work/` is laid over `home/`. A file at the same path replaces the one in `home/` and keeps the mode `[files]` gave it. For a difference of a line or two, do not replace the whole file: `home/.bashrc` sources a directory of snippets, and a layer drops its own file there.
- **Selection.** Only the name selects. Gripsack never looks at the host name, and `default` is reserved for the top-level tables.

A new machine is then one line. Keep a script like this beside `gripsack.toml`:

{{file machines/install.sh}}

```sh
curl -fsSL https://raw.githubusercontent.com/YOU/dotfiles/main/install.sh | sh -s -- vm
```

`--locked` takes every pin from the lock, `--yes` makes the clone your home, and `--take-over` replaces the files the machine came with, keeping each one for a rollback.

- **One lock.** `gripsack.lock` pins every tool of the file, so all machines get the same bytes, and each fetches only what its layers use.
- **Mirrors.** A mirror changes where a download comes from, at fetch time only. The mirrors of the environment you applied serve everything `grip` fetches on that machine, projects included. The lock keeps the upstream URL and the digest, so a mirror can never change what you get. Tools with a registry of their own (uv, pip, npm, cargo) are pointed at a corporate index by their own configuration, an ordinary dotfile such as `home.work/.config/uv/uv.toml`.
- **Secrets** stay outside. The `secrets` hook above asks `age`, `sops`, `pass` or a vault and writes the file itself.

The [Multiple machines]({{wiki}}/Multiple-machines) guide on the wiki covers each of these in full, with corporate networks and machines that are rebuilt every week.

## Where next

- The [reference](/reference.html) lists every table and key of `gripsack.toml`, the lock and every command.
- [Outside Gripsack](/outside.html) shows services, scheduled jobs, tasks and PyPI packages with Compose, systemd, `just` and `uv`.
- On the wiki: [Multiple machines]({{wiki}}/Multiple-machines), [Validating configs]({{wiki}}/Validating-configs) before you commit them, the [FAQ]({{wiki}}/FAQ) and the [operations notes]({{wiki}}/Operations).
