#!/usr/bin/env python3
"""Write the repetitive part of gripsack.toml. You run this; grip never does."""

TOOLS = {  # package: (repository, release asset, command)
    "ripgrep": ("BurntSushi/ripgrep", "ripgrep-{version}-x86_64-unknown-linux-musl.tar.gz", "rg"),
    "fd": ("sharkdp/fd", "fd-{version}-x86_64-unknown-linux-musl.tar.gz", "fd"),
    "bat": ("sharkdp/bat", "bat-{version}-x86_64-unknown-linux-musl.tar.gz", "bat"),
}

print(open("gripsack.head.toml").read(), end="")
for name, (repo, asset, command) in TOOLS.items():
    print(f"""
[packages.{name}]
source = "github_release"
repo = "{repo}"
asset = "{asset}"
archive_root = "single_directory"
commands = {{ {command} = "{command}" }}""")
