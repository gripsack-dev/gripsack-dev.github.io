# Environments

An environment selects packages and command exports for native execution. A profile can expose that same environment to your shell and editor through managed launchers. Neither requires Docker.

## A coherent Conda toolchain

`conda.environment` solves one coherent environment, including its transitive dependencies. This complete workspace exposes ripgrep both to project commands and to a personal profile:

<!-- example: examples/workspaces/07-conda-launchers/gripsack.ts -->
```typescript
import {
  conda, defineWorkspace, environment, pkg, profile, provider,
  targetPlatform, workspace,
} from "@gripsack/core";

const target = targetPlatform({ os: "linux", arch: "x86_64" });
const tools = pkg("tools", {
  producer: provider(conda.environment({
    channels: ["conda-forge"],
    packages: { ripgrep: "*" },
    systemRequirements: {
      libc: { family: "glibc", version: "2.28" },
      linux: "4.18",
    },
  })),
  commands: { rg: "bin/rg" },
  target,
  layout: { kind: "prefix_materialized" },
});
const search = environment("search", { packages: ["tools"], target });
const personal = profile("personal", {
  environment: "search",
  launchers: { directory: "~/.local/bin", commands: ["rg"] },
});

export default defineWorkspace(() => workspace({ outputs: [tools, search, personal] }));
```

```sh
grip update
grip run --env search -- rg --version
grip plan personal
grip apply personal
```

Review the lock change. `grip run` executes without deploying anything personal; `grip apply personal` deploys the launchers through a generation.

Package constraints are Conda MatchSpecs: `"*"`, `"==25.07.1"` for exact equality, `"=25.07"` for a prefix or `">=25.07.1,<26"` for a range. A bare `"25.07.1"` is not a valid constraint. The lock fixes exact archive identities regardless of the authored range.

## Hash-pinned Python wheels

A coherent `conda.environment` can also declare `wheels: [{ name, version, url, sha256 }]` alongside its Conda packages. Use canonical lowercase wheel names, exact versions, explicit HTTPS wheel URLs without credentials/query strings/fragments, and independently approved SHA-256 values. The selected Python runtime and wheel dependencies must already belong to the declared environment; this is not an implicit PyPI solve. Imported Pixi locks can select supported hash-pinned wheel records too.

The core validates metadata, RECORD ownership, dependencies, Python requirements and platform tags. Its pinned helper uses the maintained UV wheel installer offline; original wheel bytes are retained for reconstruction at the actual recipient prefix. Conda/wheel ownership collisions reject rather than overwrite. Binary manylinux wheels require an explicit compatible glibc baseline, checked again on the receiving host.

Native environments own their runtime libraries, with one exception conda-forge itself makes: its platform libraries (the CDT set: X11 client libraries such as `libX11.so.6`, OpenGL/EGL and ALSA) come from the host. conda-forge's Python pulls in Tk, which links `libX11` this way. `grip build` and `grip apply` note which host platform libraries a prefix uses. Declare `strict: true` in `conda.environment` to refuse such a prefix; then add the library to the closure, for example `"xorg-libx11": "*"`. Anything else missing from the closure is reported instead of being searched for in ambient library paths.

## Activation scripts, gcc and ABI

Some Conda packages ship `etc/conda/activate.d/*.sh` scripts (libxml2-16 through clang, llvm and lxml; libglib through matplotlib). Gripsack admits **export-only** scripts and never executes them: a deterministic shell-subset interpreter evaluates the exports from the verified installed prefix with ambient variables unset. The resulting variables apply in profile shells, in `grip run` and tasks, and in command wrappers (the declaring environment overrides them). They are named when the package is built.

Everything else is still refused, naming the script and the packages that require it: scripts outside the subset, `pre-link`, `post-link` and `pre-unlink` scripts, and non-`.sh` activation files.

conda `gcc` and `gxx` environments work. Files under a `sysroot/` target tree are not scanned as host executables, and a refused system library names the file that needs it.

## A GCC toolchain

A modern compiler as a project environment keeps the system compiler the default. This complete workspace provides GCC 15, CMake and Ninja:

<!-- example: examples/workspaces/18-conda-cxx-toolchain/gripsack.ts -->
```typescript
// A modern GCC as a project environment: the system compiler stays the
// default, and `grip run --repo <this repo> --env cpp -- g++ main.cpp` (or
// `grip shell cpp`) uses GCC 15 in whichever directory you call it from.
//
// The sysroot pins the glibc that compiled programs link against. Keep it at
// or above your host's glibc when that is ≥ 2.34: an older sysroot makes
// `g++` fail to link with "undefined reference to dladdr@GLIBC_2.2.5", and
// `grip check` warns (W301). Built binaries then need that glibc to run.
import {
  conda, defineWorkspace, environment, pkg, provider, targetPlatform, workspace,
} from "@gripsack/core";

const target = targetPlatform({ os: "linux", arch: "x86_64" });
const glibc = "2.39"; // Ubuntu 24.04

const toolchain = pkg("cpp-toolchain", {
  producer: provider(conda.environment({
    channels: ["conda-forge"],
    packages: { gcc: "15.*", gxx: "15.*", cmake: "*", ninja: "*", "sysroot_linux-64": `${glibc}.*` },
    systemRequirements: { libc: { family: "glibc", version: glibc }, linux: "4.18" },
  })),
  commands: { gcc: "bin/gcc", "g++": "bin/g++", cmake: "bin/cmake", ninja: "bin/ninja" },
  target,
  layout: { kind: "prefix_materialized" },
});

export default defineWorkspace(() => workspace({
  outputs: [toolchain, environment("cpp", { packages: ["cpp-toolchain"], target, env: { CC: "gcc", CXX: "g++" } })],
}));
```

```sh
grip update
cd ~/src/project
grip run --repo ~/env --env cpp -- g++ -std=c++23 main.cpp
grip shell --repo ~/env cpp
```

The `sysroot_linux-64` pin fixes the glibc that compiled programs link against. Keep it at or above the host's glibc when that is 2.34 or newer (Ubuntu 24.04 and current WSL ship 2.39). With an older sysroot the environment realizes, but `g++ main.cpp` fails to link with `undefined reference to dladdr@GLIBC_2.2.5`; `grip check`, `grip run` and `grip shell` warn about that lock (W301, never an error) and name the pin that fixes it. Programs built this way need that glibc to run.

Language servers such as clangd do not see an environment that is not on `PATH`. Point them at the toolchain's headers explicitly, for example through a clangd config written by a `post_link` hook.

## ABI selection

An environment whose target omits `abi` admits ABI-specific members, such as an `abi: "gnu"` package that needs `hostRuntime`. An environment that declares an ABI still requires it exactly.

Source distributions, editable packages, executable startup files (`.pth`, `sitecustomize`, `usercustomize`) and arbitrary wheel `.data/scripts` are unsupported. Standard metadata-declared console entrypoints are supported. Missing dependencies are not resolved during installation, and package installation scripts are not executed. See [native sharing](sharing.md#conda-and-wheel-reconstruction) for the offline transfer boundary and the [exact SDK reference](https://github.com/gripsack-dev/gripsack/blob/{release_source}/typescript/README.md) for authoring details.

## Solve baselines

`systemRequirements` fixes the libc and kernel baseline the solve assumes. Without one, `grip update` measures the host it runs on. The recorded baseline is checked again on every host that runs the result, together with CPU and runtime requirements. A baseline is not a guarantee that every selected archive runs on every distribution.

Keep required libraries in the complete closure. A successful version command alone does not prove editor, language-server or graphical behavior. Exercise the actual consumer on the host where you deploy it.

Unsupported Conda lifecycle scripts and payload policies fail before publication; importing a lock does not bypass those checks.

## Import a Pixi lock explicitly

Use `pixi.fromLock` when another workflow owns the solve. Capture both the existing manifest and its lock as named inputs, then select the lock's environment. This complete declaration expects a `default` environment exporting ripgrep in those files:

<!-- example: examples/workspaces/08-pixi-import/gripsack.ts -->
```typescript
import {
  defineWorkspace, environment, inputFile, pixi, pkg, provider,
  targetPlatform, workspace,
} from "@gripsack/core";

const target = targetPlatform({ os: "linux", arch: "x86_64" });
const inputs = [
  inputFile("pixi-manifest", "pixi.toml"),
  inputFile("pixi-lock", "pixi.lock"),
];
const tools = pkg("tools", {
  producer: provider(pixi.fromLock({
    manifest: "pixi-manifest",
    lock: "pixi-lock",
    environment: "default",
  })),
  commands: { rg: "bin/rg" },
  target,
  layout: { kind: "prefix_materialized" },
});
const search = environment("search", { packages: ["tools"], target });

export default defineWorkspace(() => workspace({ inputs, outputs: [tools, search] }));
```

`grip update` imports the selected lock; it does **not** run Pixi, upgrade packages or rewrite `pixi.lock`. To change the solve, update the manifest/lock with your Pixi workflow first, review them, run `grip update`, then review the resulting lock change. Frozen consumers refuse changed imported inputs until that explicit update. Gripsack's import and materialization do not require a `pixi` executable on `PATH`.

## Typed artifact environment values

Since core 0.56.0, `artifact(output, selector)` in an environment's `env` values expands version and platform tokens against the **referenced package's** locked source. For example, `artifact("tool", "tool-{version.bare}/lib")` selects that package's concrete library directory, not a directory derived from another package's version. The same rule applies in command env and cwd, as well as exec arguments; see [typed command selectors](tasks.md#typed-artifact-selectors). In 0.55, command and environment artifact selectors were literal.

A plain string in an `env` map (`environment`, `exec`, `runBash`, or the fluent `.env(name, value)`) is literal text, the same as `lit(...)`; since 0.61 both emit identical IR. A value that is neither a string nor a typed argument is refused, naming the key and the accepted forms. Literal text does not interpolate release tokens. Missing required versions, unknown tokens and unsafe expanded paths fail with declaration provenance. Filesystem selection checks canonical containment, including working directories; `"."` remains the whole-artifact selector.

Plans expose concrete selectors from the lock without fetching or checking their existence. Retained launchers and portable environment bindings keep concrete values rather than re-expanding against a newer workspace. Import preserves the meaning of historical literal selectors too.

## Run where you work

`grip run` and `grip shell` start in the directory you call them from, so an environment declared in one repository serves projects anywhere:

```sh
cd ~/src/project
grip run --repo ~/dotfiles --env cpp -- g++ main.cpp       # compiles ./main.cpp
grip shell --repo ~/dotfiles cpp                          # a shell here, with GCC 15 first on PATH
grip run --repo ~/dotfiles --env cpp --cwd ~/src/other -- make
```

`--cwd <dir>` picks another directory; a missing one is refused before anything is evaluated or realized. Without `--repo` the repository is the current directory, as before. `grip task` still runs in the checkout. Before 0.61, `--repo` runs started in the workspace root.

`grip shell` and an interactive `grip run` take the terminal for the child and give it back when it exits, including under an outer job-control shell such as interactive bash; since 0.62 neither leaves grip stopped. A small shell function makes the environment a command:

```sh
cppenv() { grip shell --repo ~/dotfiles cpp "$@"; }
```

## Personal launchers

A profile's `launchers.directory` and `launchers.commands` are explicit. Only uniquely resolved exports from its selected environment become launchers; missing or ambiguous commands fail before mutation. Add the chosen directory to your shell, editor or SSH session's `PATH` yourself. Gripsack does not modify those programs' environments implicitly.

Launchers use the absolute installed core path and retained private state. They re-admit the package/runtime contract on invocation. Keep both available; if the binary moves, restore it or reapply using the replacement core. Do not hand-edit generated launchers.

Use the same UID that owns the state. An explicit `/usr/local/bin` destination does not turn a private store into a multi-user installation; do not make trusted-remote records or journals world-accessible.

## Generations and rollback

`grip generations` lists retained generations; `grip rollback` restores a previous managed state, including retained package roots and launcher bindings. It does not re-solve the environment or rebuild packages. Keep recovery data until you have exercised the deployed commands and configuration.

For scoped project execution, use `grip run --env search -- COMMAND` or `grip shell search`. Add [Docker services](services.md) for an explicit project database. For files alongside a toolchain, see [profiles and dotfiles](adopting.md).
