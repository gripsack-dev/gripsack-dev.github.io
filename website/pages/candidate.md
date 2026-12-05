# Try the 1.0 release candidate

Gripsack 1.0.0-rc.1 is a release candidate: a build of 1.0 published so you can run it on a real workspace before the formats freeze. It is not the release, and the [install command](/start.html#install) does not give it to you.

## What a candidate promises

Nothing. It exists to find what must still change, so:

- **1.0.0 may refuse or misread what it writes**: its `gripsack.lock` and its state directory. The formats freeze at the 1.0.0 tag, not at a candidate.
- **Run it with a scratch `GRIPSACK_HOME`**, so its store and generations never mix with real ones.
- **Do not commit the `gripsack.lock` it writes.** Work on a copy of your workspace, or put the lock back with `git restore gripsack.lock` when you are done.
- **`apply` and `rollback` change your real home directory.** A scratch `GRIPSACK_HOME` moves Gripsack's own state, not `~`. Try them in a throwaway account, a container or a virtual machine.

`curl … install.sh | sh` and `grip self-update` follow the latest release, which is {{released}}, and never offer a candidate. Gripsack 1.0 reads `gripsack.toml` and nothing of earlier releases: no `gripsack.ts`, no 0.x lock or state.

## Install by hand

Linux x86_64, WSL2 included. Download the archive, check it and unpack it:

```sh
v=1.0.0-rc.1
base=https://github.com/gripsack-dev/gripsack/releases/download/core-v$v
name=gripsack-$v-x86_64-unknown-linux-musl
curl -fL -O "$base/$name.tar.gz" -O "$base/$name.tar.gz.sha256"
sha256sum -c "$name.tar.gz.sha256"
tar -xzf "$name.tar.gz"
./$name/grip --version      # grip 1.0.0-rc.1
```

Keep it in a directory of its own, and not on your `PATH` ahead of an installed `grip`. Then give it a scratch state directory and start with the commands that change nothing in your home directory:

```sh
grip=$PWD/$name/grip
export GRIPSACK_HOME=$(mktemp -d)
cd ~/src/copy-of-your-workspace
$grip check             # every mistake in the file and the lock, offline
$grip lock              # writes gripsack.lock: do not commit it
$grip plan              # what apply would change in your home directory
```

The assets are not signed: the checksum detects a corrupt download, not a replaced one. They are on the [release page]({{repo}}/releases/tag/core-v1.0.0-rc.1).

## What rc.1 does

| Command | In rc.1 |
|---|---|
| `grip init`, `check`, `lock`, `update` | Yes. `check --json` too |
| `grip sync`, `run`, `shell` | Yes, with `GRIPSACK_SHELL` and `GRIPSACK_ROOT` for [your prompt](/reference.html#environments) |
| `grip plan`, `apply`, `rollback` | Yes, as generations. `plan --check` exits 1 unless an apply would do nothing |
| `grip self-update` | Yes. It offers releases only, never a candidate |
| `grip generations`, `status`, `gc`, `doctor` | Not yet. They answer `E0701` and come in a later candidate |
| `grip add`, `remove`, `adopt`, `env`, `hook` | Reserved for 1.1 and 1.2. They answer `E0701` with the release that brings them |

- **Tools.** `github:`, `url:`, `git:`, `path:` and `conda:` tools lock, fetch and run. A Conda tool is solved by the Conda helper, which is fetched on first use from this candidate's own release and checked against its digest.
- **Hooks** run after an apply, with the interpreter their [first line](/reference.html#hooks) names.
- **Shared and private state.** Deployed links resolve for other users; copies, blocks and displaced files stay yours. See [State](/reference.html#state).
- **The network.** Tokens, `HTTPS_PROXY` and `SSL_CERT_FILE` work as the [reference](/reference.html#the-network) says, also for GitHub Enterprise.
- **Not in rc.1.** [Mirrors](/reference.html#mirrors) are read and checked, but downloads do not go through them yet. `grip check` does not yet report a lock that exceeds a stated glibc (`E0224`). Both come in the next candidate.

## Tell us what you found

Report what breaks, what surprised you and what you would change in the file or the lock on [gripsack#485]({{repo}}/issues/485), the issue that gates 1.0.0. A new issue is fine too. That is what this candidate is for.

The [changelog]({{repo}}/blob/release/1.0.0/CHANGELOG.md) lists everything rc.1 changes.
