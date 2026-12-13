# Reference

Every table and key of `gripsack.toml`, the shape of `gripsack.lock`, and every `grip` command.

## The file

A directory with a `gripsack.toml` is a workspace. `gripsack.lock` beside it records the exact versions and hashes. Commit both.

All tables are optional, and an empty file is valid. The file is data: there are no includes, conditions, loops, variables or templates, and reading it never runs anything. Unknown keys, duplicate keys and references to something undeclared are errors, reported with a code, the line and column, and what to do.

| Table | Holds |
|---|---|
| [`[tools]`](#tools) | The tools of the default environment, one per line |
| [`[env]`](#variables) | Variables of the default environment |
| [`[environments.NAME]`](#environments) | What a named environment adds to the default, and the environments it `extends`. For `-e NAME` and `grip apply NAME` |
| [`[files]`](#files) | Home only. Destinations that are not plain links from `home/` |
| [`[hooks]`](#hooks) | Home only. Scripts run after an apply |
| [`[home]`](#home-settings) | Home only. `keep_generations` and `exclude` |
| [`[mirrors]`](#mirrors) | Home only. URL prefixes to download from somewhere else |
| [`[defaults]`](#choosing-a-release-file) | `libc`, the preferred kind of release file, and `glibc`, the glibc the lock is made for |

There is no version key. A file written for a future, incompatible format will say `schema = 2`, and 1.0 refuses it with "this file needs a newer grip".

### Migrating a home from 0.x

1. Use lower-case tool, environment and hook names. For example, a 0.x output named `dataTools` cannot be a 1.0 tool name (`E0105`); call it `data-tools` and update references to it. Shell variable names need not change.
2. Before the first apply, open `~/.bashrc`. If it contains a block starting with `# >>> gripsack module=… >>>`, save any lines you want in the new workspace, then cut out the old block, including its closing marker. Leave the rest of the file alone. 1.0 does not recognize the 0.x markers.
3. Move the old state aside before applying. To discard it instead, follow the [state removal instructions](#state): the store is read-only in both 0.x and 1.0.
4. Run `grip plan` and review the destinations. Most existing links from 0.x need consent on the first apply: use `grip apply --take-over ~/.local/bin/NAME` for a refused link you intend to replace. A bare `--take-over` consents to **all** refused destinations in the plan.

## Project and home

The same format is used in two places.

| | Project | Home |
|---|---|---|
| Found | The nearest `gripsack.toml` at or above the current directory | `~/.config/gripsack/gripsack.toml`, usually a link to your dotfiles repository |
| Used by | `shell`, `run`, `sync`, `lock`, `update`, `check` | The same commands when no project is found, or with `--home`. Always by `plan`, `apply`, `rollback`, `generations`, `status` |
| Tools reach `PATH` through | The shell or command that `grip` starts | Links in `~/.local/bin` |
| Files, hooks and mirrors | `home/`, `home.NAME/`, `[files]`, `[hooks]`, `[home]` and `[mirrors]` are not used. `grip check` says so in a note | Deployed by `grip apply`. The mirrors then serve every fetch on the machine |

Inside `grip shell`, `PATH` is the project's commands and then whatever it was before, which already contains `~/.local/bin`. A project tool shadows a home tool of the same name, and every other home tool stays available. Both use one store, so identical pins are kept once. There is exactly one home, and a project never writes to your home directory.

## Tools

A tool is a name and a source. The short form is one string; the table form adds keys.

{{toml reference/gripsack.toml: tools, tools.fonts.url}}

| Short form | Table key | The lock pins | `grip update` moves it to |
|---|---|---|---|
| `"github:OWNER/REPO[@VERSION]"` | `github` | Tag, asset URL, SHA-256, tree digest | The newest release that is not a pre-release |
| `"conda:PACKAGE[@VERSION]"` | `conda` | Every archive of the solve, by URL and SHA-256 | The newest solve |
| `"git:URL[@REF]"` | `git` | Commit and tree digest | The head of the branch or tag. A full commit never moves |
| `"url:https://…"` | `url` | SHA-256 and tree digest | The same location, read again |
| `"path:DIR"` | `path` | SHA-256 and tree digest | The same directory, read again |

| Key of the table form | Meaning | When absent |
|---|---|---|
| `version` | Limits what the lock may hold. `"14"` matches `14.1.1` and `v14.1.1`. Conda also takes `">=3.12,<3.14"` | Any version |
| `asset` | GitHub: the release file, as an exact name or a glob. It must match exactly one | [Chosen for you](#choosing-a-release-file) |
| `bin` | Commands to expose: names, or `{ name = "path" }` for an alias. `[]` exposes none | Found in the tool |
| `with` | Conda: further match specifications, solved into the same prefix | None |
| `channels` | Conda: channels in priority order | `["conda-forge"]` |
| `host` | GitHub: a GitHub Enterprise Server, as a bare host name such as `"ghe.corp.example"`. Never a token: see [the network](#the-network) | github.com |
| `glibc` | The glibc the tool is locked for, for a lock shared with older machines. A Conda tool is solved for it; a GitHub or URL download that needs more is refused (`E0224`). Not for `git:` and `path:` | The least glibc of the environments that contain the tool (1.1; see [Choosing a release file](#choosing-a-release-file)), else `[defaults] glibc`, else the glibc of the machine that locks |

**A tool made of parts** (1.1). `url` also takes a table from a path in the tool's tree to an `https` URL, as `fonts` above: eight font weights or a set of Typst packages become one tool and one line in `[files]`. A bare file is stored at its path and an archive is unpacked under it. The lock pins each part's SHA-256 and the digest of the assembled tree, and every part is checked before it is unpacked. Two paths that are equal or nested, ignoring case, are refused (`E0129`). No command is guessed for such a tool: only `bin` names them. `grip update fonts` prints one line per part whose bytes moved. A string `url` is unchanged.

A Conda tool is one solve and one prefix. Libraries that must import each other go in one tool's `with`. Two Conda tools are isolated from each other, as two `pipx` installs are.

For a larger tool, use `[tools.NAME]` instead of putting the whole declaration on one line. Here `bin = []` keeps the Conda commands off `PATH`; a stable link names the whole prefix instead:

{{toml reference/analysis.toml}}

To supply interpreter flags, put an executable wrapper at `home/.local/bin/analysis-python` in the home workspace (`chmod +x home/.local/bin/analysis-python`):

```sh
#!/bin/sh
exec "$HOME/.local/share/analysis/bin/python3" -X "pycache_prefix=$HOME/.cache/analysis/pycache" "$@"
```

After `grip apply`, run `analysis-python` with the usual Python arguments. The wrapper follows the applied tool through the link; it never needs a store digest or generation number.

Locking solves a Conda tool with the Conda helper, a small program that only solves and downloads. It is not installed with `grip`: the first solve fetches the helper of your `grip` release, through the [mirrors](#mirrors), and checks it against the digest `grip` pins. `GRIPSACK_CONDA_HELPER` names one you placed yourself. Gripsack checks every package against the lock, keeps each once in the store and builds the tool's prefix from them by hard link, so two tools that share a package share its files.

Package scripts are never run: not the activation scripts, not the post-link scripts. Locking names the packages that carry one (`W0308`). `CONDA_PREFIX` is not set, so a tool that needs a variable gets it from `[env]`.

### What Gripsack finds out

These facts are worked out when a tool is locked, written to the lock, and never worked out again.

| Fact | Rule | Refuses when |
|---|---|---|
| Release file | See [the next section](#choosing-a-release-file) | More than one file remains. The error lists them and the `asset` line to write |
| Archive root | One directory is stripped if the archive has exactly one at the top | Never |
| Commands | Executables in `bin/`, else at the root, else in `usr/bin/`. A bare binary is one command named after the tool. Conda: what the named package itself installs in `bin/` | Two tools of one environment expose the same name |
| What the binary needs | Read from the ELF headers: static, or glibc with the version and the host libraries it needs. Checked against the machine before use | The machine cannot satisfy it |

## Choosing a release file

A GitHub release usually carries many files. Gripsack keeps those for Linux x86_64 (`x86_64`, `amd64`, `x64` and, from 1.1, `64-bit`) and drops checksums, signatures, SBOMs, source archives and distribution packages. From what is left it prefers a musl or static build, then an archive over a bare binary.

Three things decide the choice, in this order:

1. **The tool's `asset`**, an exact name or a glob such as `"fish-static-amd64-*.tar.xz"`. A glob survives version bumps. Matching no file, or more than one, fails the lock and lists the candidates.
2. **`[defaults] libc`**, one line that switches the preference of the whole file. `"musl"` is the default and prefers musl and static builds. `"gnu"` prefers glibc builds.
3. **The built-in order** described above.

{{toml reference/gripsack.toml: defaults}}

`[defaults] glibc` is the glibc the lock is made for, whichever machine locks it, so a laptop can lock for an older server. A tool's own `glibc` overrides it. A release file that needs a newer glibc is refused when it is locked (`E0224`), and `grip check` reports, offline, every locked tool that needs more than the glibc stated for it. Lowering the value therefore names every tool that has to change. Without it, the glibc of the machine that locks decides.

From 1.1 an environment can state the glibc of its own machines, `glibc = "2.39"` in `[environments.laptop]`, so the tools only the laptop has need not repeat it one by one. A tool is held to its own `glibc`, else to the least glibc of the environments that contain it, so `grip check` still names every tool the oldest machine would run. When `check` refuses, its help names the line to change: the tool's, `[environments.NAME]` or `[defaults]`. A file that states no environment `glibc` locks exactly as in 1.0.

If more than one file still remains, Gripsack refuses and asks. It never picks at random:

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

The chosen file is recorded in the lock, and `grip plan` and `grip update` show it. A later release of Gripsack may learn to choose in more cases. It will never move a pin by itself: a changed preference takes effect only on `grip update`, which prints it.

## Variables

{{toml reference/gripsack.toml: env}}

Values are literal strings. A leading `~/` is expanded. `PATH` is not allowed: commands reach the `PATH` through tools.

In a project the variables are set for the shell or command `grip` starts. At home, `grip apply` writes them to `current/session/env.sh` and `env.fish` in the [state directory](#state), for your shell profile to source.

## Environments

An environment is what `shell`, `run` and `apply` act on. The default environment is the top-level tables. A named environment is the default plus its own additions:

{{toml reference/gripsack.toml: environments.cpp.tools, environments.cpp.env}}

```sh
grip shell -e cpp
grip run -e cpp -- cmake -B build
```

**CMake with direnv.** After updating a project's compiler or libraries, configure affected build directories again (`cmake -B build --fresh` with CMake 3.24 or later, or configure a new directory) and reload clangd's compilation database. CMake can cache an absolute path to the old compiler in both `CMakeCache.txt` and `compile_commands.json`. An `.envrc` that watches `gripsack.lock` and launches the new environment replaces the project's last-prepared root at the next prompt. `grip gc` can then collect the old compiler even though those files still name it. A build directory is not a GC root. Gripsack does not delete or rewrite it.

| Table or key | Holds |
|---|---|
| `[environments.NAME.tools]` | Further tools, in the same forms as `[tools]`. Tool names are unique in the whole file |
| `[environments.NAME.env]` | Further variables |
| `[environments.NAME.files]`, `[environments.NAME.hooks]` | Home only. Further files and hooks, deployed by `grip apply NAME` |
| `[environments.NAME.mirrors]` | Home only. [Mirrors](#mirrors): URL prefixes to download from somewhere else |
| `extends = ["A", "B"]` in `[environments.NAME]` | NAME also has everything the environments A and B have. See [Layers](#layers) |
| `glibc = "2.39"` in `[environments.NAME]` | 1.1. The glibc of the machines that apply NAME. See [Choosing a release file](#choosing-a-release-file) |
| `bin = "DIR"` in `[environments.NAME]` | Home only, 1.1. Where NAME's commands are linked instead of `~/.local/bin`. See [Home settings](#home-settings) |
| A directory `home.NAME/` beside `home/` | Home only. [Files laid over `home/`](#files) when NAME is applied |

The name `default` is reserved. It means the top-level tables, as in `grip apply default` and `-e default`, and `[environments.default]` is an error.

`grip shell` and `grip run` tell the process they start where it is:

| Variable | Value |
|---|---|
| `GRIPSACK_SHELL` | The environment's name: `default`, or `cpp` after `-e cpp`. In a project the project directory's name comes first: `api`, or `api:cpp` |
| `GRIPSACK_ROOT` | The root of the workspace |

A `grip shell` inside another replaces both. Gripsack does not change your prompt. Show the variable with the prompt's own means, such as Starship's `env_var` module:

{{file dotfiles/home/.config/starship.toml}}

In plain bash, one line in `~/.bashrc` does the same:

```bash
PS1='${GRIPSACK_SHELL:+($GRIPSACK_SHELL) }'"$PS1"
```

## Layers

At home, a machine is the environment you apply there, and `extends` builds it from layers. This is how [several machines](/start.html#several-machines) share one repository:

{{toml reference/gripsack.toml: environments.work.env, environments.work.mirrors, environments.wsl.files, environments.laptop}}

The layers of an environment are the default, then the environments in its `extends` in the order written, then the environment itself. Everything a layer contributes has a key, and the latest layer that has the key supplies it:

| A layer contributes | Key | When two layers have the key |
|---|---|---|
| Tools | Tool name | Cannot happen. Names are unique in the file, so tools only add |
| Variables, hooks, mirrors | Variable name, hook name, URL prefix | The later layer wins |
| Files under `home/` and `home.NAME/` | Path under `~` | The later layer's content wins. The mode stays what `[files]` says |
| `[files]` entries | Destination | The later layer's entry wins, as a whole |
| The command directory and the glibc (1.1) | `bin`, `glibc` | The later layer wins; `[home] bin` and `[defaults] glibc` are the default's |

A layer adds or replaces. It never removes: what one machine must not have goes in a layer that the other machines extend. Layers are one level deep, so an environment named in `extends` cannot have an `extends` of its own. `extends` also counts for `-e NAME`.

Which environment a home has is said once, by name, and remembered in the generation:

| Command | Environment |
|---|---|
| `grip apply NAME`, `grip plan NAME` | NAME |
| `grip apply`, `grip plan` | The one applied last. The default, if nothing was applied yet |
| `grip apply default`, `grip plan default` | The default |
| `grip run`, `grip shell`, `grip sync` | The default unless `-e NAME` is given, never the applied one. Its commands are already on your `PATH` |

Only an apply changes the choice; `grip plan vm` on the laptop just shows what the VM would get. `grip rollback` to a generation of another environment returns to that environment. Nothing selects an environment but its name: Gripsack does not read the host name, the user or a variable. Switching is one generation, in which the destinations only the old environment had are removed.

### Mirrors

Home only. A mirror is another place to get the same bytes. `[environments.NAME.mirrors]` holds the rules of a layer, and a top-level `[mirrors]` those of every machine. A rule maps one `https` URL prefix that ends in `/` to another, as in the file above.

| | Rule |
|---|---|
| What is rewritten | Every URL requested to lock or to fetch a tool: release lists and files, redirect targets, Conda channels and packages, the Conda helper, `git:` and `url:` sources. Not `grip self-update` |
| Which rule | The one with the longest prefix that starts the URL, applied once. No match: the URL as it is |
| Which rules | Those of the home's current generation, for every fetch on the machine, projects included. `grip apply` uses those of the environment it applies. A project's file holds none: the machine's owner chooses the route, not a clone |
| What is checked | What the lock names. The digests are compared exactly as without a mirror, and an error names the rule that routed the request (`E0301`, `E0302`, `E0305`). There is no fallback to upstream |
| What is recorded | Nothing. The lock keeps the upstream URL, so it is the same behind a mirror and without one |

A mirror changes where a download comes from, and never what you get. Lock where upstream is reachable, then use `--locked` behind the mirror; locking there works only if the mirror also serves the release lists and the channel index. If the current generation cannot be read, a fetch fails (`E0509`) instead of going upstream without the rules. A mirror is an `https` prefix without credentials (`E0110`), and it never receives a token.

Mirrors cover what Gripsack downloads. A tool with a registry of its own (uv, pip, npm, cargo) reads its own configuration, which is a dotfile like any other: `home.work/.config/uv/uv.toml`. [Multiple machines]({{wiki}}/Multiple-machines#mirrors-and-corporate-networks) on the wiki shows a corporate network, and [the network](#the-network) lists the proxy, certificate and token variables.

## Files

Home only. Every regular file under `home/` in the workspace is deployed as a link at the same path under `~`: `home/.config/nvim/init.lua` becomes `~/.config/nvim/init.lua` without a line in the file. Directories are created as needed and never owned. `[files]` holds only the exceptions:

{{toml reference/gripsack.toml: files}}

The key is the destination, `~/…` or an absolute path, so TOML itself rejects a destination written twice.

| Value | The destination is | Use it for |
|---|---|---|
| `"link"`, or no entry at all | A link to read-only content that follows the current generation | Configuration the application only reads |
| `"copy"` | A real file. Later edits are detected and kept | Files the application rewrites |
| `"block"` | One marked section of a file that others also write | `~/.bashrc`, `~/.profile` |
| `{ link = "PATH" }`, `{ copy = "PATH" }`, `{ block = "PATH" }` | The same, from a file or tree elsewhere in the workspace. Trees take `exclude = ["GLOB"]` | Sources outside `home/`, destinations outside `~` |
| `{ tool = "NAME" }`, optionally with `path = "GLOB"` | A link to a tool's tree, or to the one file or directory the glob matches | Plugins and libraries |
| `{ symlink = "/PATH" }` (1.1) | A link to an absolute path Gripsack does not manage. The target is never read and may be missing; `grip doctor` warns when it is (`W0517`). A target inside the state directory, or the link itself, is refused (`E0516`) | A vendor's program, such as `/opt/corp/bin/clangd` |

The mode is never guessed, because it decides whether your edits survive. The executable bit comes from the source file; other permission bits are not managed.

A directory `home.NAME/` beside `home/` holds the files of environment NAME, by the same rule. It is deployed only when NAME is a [layer](#layers) of the applied environment, laid over `home/`: a file at the same path replaces the content, and the destination keeps the mode `[files]` gives it. So `"~/.bashrc" = "block"` is written once, and `home.work/.bashrc` changes only what the block holds at work. A `home.NAME/` without an environment NAME in the file is not deployed, and `grip check` warns about it.

A file holds at most one Gripsack block, and its marker is always `gripsack`, whichever environment is applied. Switching environments rewrites the block in place. When several layers add to one shell profile, let the block source a directory of snippets, such as `~/.config/shell/rc.d/*.sh`, and give each layer a file in it.

Gripsack writes a destination only when it is absent, still holds what Gripsack put there, or already holds the same bytes. An edited copy is left alone and reported. Any other file is refused unless `--take-over` names it. A bare `--take-over`, written after the environment's name, consents for every refused destination of the plan. A file that is taken over is kept, and comes back when you roll back or stop managing the path. [How apply works](#how-apply-works) gives the exact rule.

### Running as root

A deployed link points into the store; it is not a separate copy. Read-only modes protect against ordinary writes, not writes by root. For example, when `fc-cache` writes a `.uuid` through a linked font directory, it changes the store tree for every generation that uses it.

Run `grip doctor --store` after running cache writers such as fontconfig, pip or npm as root. A clean `apply` or `status` is not an integrity check. Prefer a `copy` for a workspace file that a consumer modifies. For a linked tool directory, direct the program's cache elsewhere or give it a writable copy outside the store.

## Hooks

Home only. A hook is a script in the workspace that runs after an apply. Reading `gripsack.toml` never executes anything; the script is an ordinary file.

{{toml reference/gripsack.toml: hooks}}

{{file reference/hooks/bat-cache.bash}}

| Form | Meaning |
|---|---|
| `NAME = "SCRIPT"` | Run this script |
| `NAME = { run = "SCRIPT", env = { … } }` | Run it with variables. A value is a literal string, or `{ tool = "NAME", path = "…" }` for a path inside a tool |
| `NAME = { run = "SCRIPT", watch = ["GLOB", …] }` | 1.1. Also run it when a workspace file it reads changes: its bytes, or a matched file added, renamed or removed. Globs are relative to the workspace root and `.git` is never searched. A touch, a mode change or an unmatched file does not count, and a watched link is refused (`E0509`) |

The first line of the script says where the interpreter comes from: `env` means the environment, an absolute path means the machine. The script is passed to the interpreter as an argument and need not be executable.

| First line | Runs | Refused |
|---|---|---|
| None | The machine's `/bin/sh` | As `#!/bin/sh` below |
| `#!/usr/bin/env NAME`, one name and nothing after it | The command `NAME` of the applied environment, else `bin/NAME` of the tool called `NAME`: above, the `bash` tool, which is not on your `PATH`. Your `PATH` is never searched | `E0125` when the environment has neither. `grip check` finds it for every environment, on any machine |
| `#!/ABSOLUTE/PATH`, optionally with one argument | That program of the machine, such as `/bin/bash`. Your distribution updating it makes no hook run again | `E0513` from `plan` and `apply` when the machine has no executable file there, before a generation is written |
| Anything else: a relative path, `env` with an option or a second word | | `E0125` |

A hook runs when it is due: it is new, its script, variables, tools or (1.1) watched files changed, or it has not yet succeeded. `grip plan --check` says when one is due. Every apply and every rollback ends by running the hooks that are due, in name order, after the new generation is current, and so does an interrupted apply that the next command finishes. The first apply to a home, and an apply that repairs destinations, runs every hook. A failing hook is reported (`E0505`), does not undo the generation, and runs again at the next apply until it succeeds. So write a hook so that running it twice is harmless.

A hook sees `HOME`, the environment's commands on `PATH` before `/usr/bin:/bin`, the variables of `[env]` and its own.

### Verify after apply

Keep post-apply tests in your task runner, not in a `[checks]` table. For example, if your home workspace ships `home/.config/nvim/init.lua`, put this `justfile` beside `gripsack.toml`:

```text
verify:
    test -L "$HOME/.config/nvim/init.lua"
    test -r "$HOME/.config/nvim/init.lua"
```

With `just` in the environment or on `PATH`, run these commands from the home workspace in a CI step that stops on failure:

```sh
grip apply
grip plan --check
grip run -- just verify
```

`grip plan --check` checks the managed files: it exits 1 if another apply would have work to do. `just verify` tests the result as a consumer sees it; add import or version checks there. A failed recipe makes `grip run` exit non-zero. For a named environment, pair `grip apply work` with `grip run -e work -- just verify`.

To find out who owns a destination in 1.0, use `grip status "$HOME/.config/nvim/init.lua"` instead of the old `grip why-owns`.

## Home settings

{{toml reference/gripsack.toml: home}}

| Key | Meaning | Default |
|---|---|---|
| `keep_generations` | How many generations are kept. `grip apply` prunes beyond it | `5` |
| `exclude` | Globs under `home/` and every `home.NAME/` that are not deployed | None |
| `bin` | 1.1. The directory the commands are linked into, for a machine whose `PATH` lacks `~/.local/bin`. Nothing else in it is touched, and a program of yours at a command's path is refused until `--take-over`. Switching environments and rolling back move the links. An environment's own `bin` wins | `~/.local/bin` |

Download, archive and concurrency limits are not in the file, because a cloned project must not be able to raise them. They are `GRIPSACK_*` environment variables.

## The lock

`gripsack.lock` is the only place versions live. It is TOML, written by `grip`, and meant to be committed and read in a diff. This is the lock of the three-tool home on the [front page](/):

{{toml dotfiles/gripsack.lock}}

- **One block per tool, sorted by name**, so a merge conflict stays local. There are no timestamps, host names or absolute paths.
- **Everything needed is in the file.** With the lock and its URLs, any machine reproduces the same trees and verifies them by digest. No service is asked what the latest version is.
- **`spec`** is a digest of the parsed tool declaration and applicable defaults, not the line in `gripsack.toml`. Whitespace outside values, comments, table key order and switching between an inline table and `[tools.NAME]` **never change the lock by themselves**. Reordering an array such as `channels` is a value change, not formatting. `grip lock` resolves a new tool or one whose `spec` changed; `grip update` can move a pin even when `spec` is unchanged.
- **`inferred`** lists the facts Gripsack worked out, as opposed to the ones you wrote.
- **One lock for every machine.** It holds every tool of the file, in every environment, and names no environment and no machine. Moving a tool between [layers](#layers) changes no byte of it, and each machine fetches only the tools of the environment it uses. [Mirrors](#mirrors) never enter it.
- **Facts about a platform sit in a platform table.** Only `linux-x86_64` exists today. Another platform would add a sibling table and not change the format.

| Command | Effect on the lock |
|---|---|
| `grip lock` | Completes it: resolves tools that are new or changed. Does nothing else |
| `grip lock --check` | Exits 1 if `grip lock` would change it |
| Any command that needs the lock | Completes it first, as `cargo build` does |
| `--locked` on any command | Makes a lock that needs completing an error. For CI |
| `grip update [NAME…]` | Moves every pin, or the named ones, and prints `name old → new` |
| `grip update --check` | Reports what would move. Exits 1 if anything would |

## Commands

Names and meanings are fixed from 1.0.0. Later releases only add to this table.

| Command | What it does | In |
|---|---|---|
| `grip init [DIR] [--home]` | Write a starter file. With `--home`, make this directory the home workspace | 1.0.0 |
| `grip check` | Validate the file and the lock, offline, for every environment | 1.0.0 |
| `grip lock [--check]` | Complete the lock | 1.0.0 |
| `grip update [NAME…] [--check]` | Move pins to newer versions | 1.0.0 |
| `grip sync [-e ENV]` | Fetch and unpack what the environment needs | 1.0.0 |
| `grip run [-e ENV] [--] COMMAND…` | Run one command in the environment | 1.0.0 |
| `grip shell [-e ENV]` | Open `$SHELL` in the environment | 1.0.0 |
| `grip plan [ENV] [--check]` | List the change an apply would make in your home directory. ENV is a name or `default`. With `--check`, exit 1 unless an apply would do nothing | 1.0.0 |
| `grip apply [ENV] [--take-over [PATH…]]` | Make that change, as a new generation | 1.0.0 |
| `grip rollback [N]` | Return to the previous generation, or to generation N | 1.0.0 |
| `grip generations` | List the generations kept | 1.0.0 |
| `grip status [PATH]` | The home generation and the lock at a glance. With a path, who owns it | 1.0.0 |
| `grip gc [--dry-run] [--keep N]` | Delete what nothing kept needs | 1.0.0 |
| `grip doctor [--store] [--repair]` | Check the installation. `--store` re-hashes the store, `--repair` drops what is corrupt | 1.0.0 |
| `grip self-update [--check]` | Replace `grip` with the latest release | 1.0.0 |
| `grip add SPEC… [-e ENV]` | Add tools to the file and the lock: `grip add github:sharkdp/bat` | Coming in 1.1 |
| `grip remove NAME…` | Remove tools from the file and the lock | Coming in 1.1 |
| `grip adopt PATH` | Bring an existing file of your home into `home/` and take it over | Coming in 1.1 |
| `grip env [-e ENV]` | Print the environment, for `eval` and `.envrc` | Coming in 1.2 |
| `grip hook SHELL` | Shell activation: switch the project environment on `cd`, in bash, zsh and fish | Coming in 1.2 |
| `grip status`, per destination | Which deployed files have drifted | Coming in 1.3 |

| Option | Meaning |
|---|---|
| `-C DIR` | Act as if started in DIR |
| `--home` | Use the home workspace even inside a project |
| `--locked` | Fail instead of changing the lock |
| `--yes` | Answer confirmations, for scripts and CI |
| `--verbose` | Write progress to stderr also when it is not a terminal |
| `--json` | Machine-readable output. On `check` and `plan` in 1.0.0; on every reporting command from 1.3 |

Exit status: 0 success, 1 a `--check` found a difference, 2 anything else.

Shell activation, when it arrives, is one line in your shell profile: `eval "$(grip hook bash)"`. It will only ever activate an environment you have already prepared yourself with `grip sync`, `run` or `shell`: entering a directory is never enough to run a stranger's binaries.

## How apply works

Deployment is a store, one pointer and a small rule.

1. **Store.** Every object is immutable and named by its SHA-256: tool trees, file contents, and files Gripsack displaced.
2. **Generation.** One manifest that lists every destination with its mode and digest, and beside it a tree of links into the store. A generation never changes.
3. **Pointer.** `current` is a link to one generation. It is replaced by one atomic rename.
4. **Stable links.** A linked destination points through the pointer: `~/.local/bin/rg` points to `current/bin/rg`, and `~/.config/nvim/init.lua` to `current/home/.config/nvim/init.lua`. Those targets never change, so switching generations switches every linked file and every command in one rename, with no write in your home directory.
5. **Converge.** What remains is small: links to add or remove when the set of destinations changes, and `copy` and `block` content. Each destination is brought in line by one decision and one atomic step. Doing it twice changes nothing.

`grip apply` is **stage** (fill the store, write the generation, check every destination and refuse now if one is foreign), **commit** (move the pointer), **converge**. Before commit, nothing outside the state directory has changed. An apply interrupted after commit finishes on the next `grip` command. Rollback is the same operation: move the pointer to an older generation, converge.

The decision for one destination, between the generation being left and the one being entered:

| What is there now | The new generation has this destination | It does not, and the old one did |
|---|---|---|
| Nothing | Install | Nothing to do |
| Gripsack's own: its link, or the bytes it put there | Install the new content | Remove, and put back what was displaced |
| The same bytes as the new content, in any form | Install. Nothing can be lost | |
| Anything else | Leave it and report. With `--take-over`, keep it in the store as displaced, then install | Leave it |

**Displace, never destroy.** No step deletes or overwrites your bytes in place. Installing into an occupied destination swaps the new object in and looks at what came out. If it is not what was expected, because something wrote there in between, it is kept in the store and reported.

A destination on a filesystem without atomic rename, such as a Windows drive mounted in WSL, is deployed on a best-effort basis, and `grip status` says so.

## State

Everything Gripsack keeps is under `~/.local/share/gripsack`. `GRIPSACK_HOME` moves it.

| Path | Holds |
|---|---|
| `store/` | Immutable objects by SHA-256 that links resolve to: tool trees and the content of linked files |
| `private/` | Immutable objects that are yours alone: the content of copies and blocks, hook scripts, session files and displaced files |
| `generations/N/manifest` | Every destination of generation N with its mode and digest, its tools and hooks, and the name of its environment |
| `generations/N/home/`, `bin/`, `session/` | Links into the store, derived from the manifest |
| `current` | A link to one generation. Links in your home directory point through it |
| `pending` | The generation being left while an apply is unfinished |
| `roots/` | What running shells and known projects still need, read by `grip gc` |
| `format` | `1`. Move pre-1.0 state aside before applying |

If `format` is missing but `store/`, `generations/` or `roots/` remains, the directory looks like incomplete or damaged 1.0 state, for example after a partial deletion. This is not evidence that the state predates 1.0, even if grip 1.0.0 reports it that way.

Prefer `grip gc` to reclaim space. Removing the whole state **loses rollback history and displaced files**; tools can be fetched from the lock and managed files restored from the workspace. If you intend to discard a 0.x or 1.0 state directory, check its exact path first. The store is read-only, so make it writable before removing it:

```sh
DIR="${GRIPSACK_HOME:-$HOME/.local/share/gripsack}"
printf '%s\n' "$DIR"    # confirm this is the state directory, not your home or workspace
```

```sh
chmod -R u+w -- "$DIR" && rm -rf -- "$DIR"
```

### Shared and private

Every link in your home directory resolves through the state directory, so another user who runs a deployed command (a service account, `sudo -u`, a container with another uid) must be able to pass through it. That is why there are two roots:

| Root | Holds | Who reaches it |
|---|---|---|
| `store/` | What a link resolves to: tools and the content of `link` files. Only the lock and the workspace fill it | Anyone who can reach the state directory. Its directories can be passed through by name and never listed (`0711`) |
| `private/` | Everything else: copies, blocks, hook scripts, the session files with your `[env]` values, and every file taken out of your home directory | You alone (`0700`) |

A linked file is as readable as the state directory. A file that must stay private is a `copy`: a real file, with the permissions you give it, whose bytes are nowhere another user can read.

The state directory is created `0711`, and an existing one keeps its mode: `chmod 700 ~/.local/share/gripsack` closes all of it, links included, and `chmod 711` opens it again. Gripsack never widens a mode it did not set. It refuses a state directory where group or others can write to `store/` or `generations/`, or have any access to a private directory (`E0509`).

## The network

Gripsack reads these variables from its own environment when a command starts, and from nowhere else: not from `gripsack.toml`, `[env]` or the lock.

| Variable | Used for |
|---|---|
| `GH_TOKEN`, else `GITHUB_TOKEN` | Requests to `https://api.github.com/`. Anonymous requests are limited to 60 per hour, so set one if you track more than a few releases |
| `GH_ENTERPRISE_TOKEN`, else `GITHUB_ENTERPRISE_TOKEN`, with `GH_HOST` | Requests to the API of the host `GH_HOST` names, for tools with that [`host`](#tools). A tool on another host gets no token |
| `HTTPS_PROXY`, `ALL_PROXY`, `NO_PROXY`, in either case | Every request, `git` and the Conda helper. A proxy is an `http://` URL, with a user and a password if it asks for them. A `socks` proxy is refused |
| `SSL_CERT_FILE`, `SSL_CERT_DIR` | The same three, in place of the system's trust store. A proxy that re-signs TLS works when its certificate authority is in one of them, or in the system's store |

- **A token goes only to its own API**, over `https`. It never reaches a release file's host, a redirect target, a mirror, a Conda channel, a `url:` or `git:` source, `git`, the Conda helper or a hook, and it is in no file and no message.
- **When a private GitHub refuses a request**, the error says whether a token was sent, from which variable, and what to set: `no token was sent: GH_HOST is unset; set GH_HOST=ghe.corp.example and GH_ENTERPRISE_TOKEN`.
- **A private repository on github.com** is not a source in 1.0.0: its release files are fetched without a token.

On a corporate network, these variables come from your shell, and the [mirrors](#mirrors) of a layer say where downloads come from. The [operations notes]({{wiki}}/Operations) cover logs, limits and recovery.
