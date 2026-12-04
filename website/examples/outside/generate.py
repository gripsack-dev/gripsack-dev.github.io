#!/usr/bin/env python3
"""Write gripsack.toml from a shorter description. You run this; grip never does."""

RELEASES = ["BurntSushi/ripgrep", "sharkdp/fd", "sharkdp/bat", "casey/just"]
MACHINES = {"laptop": ["helix", "gh"], "server": ["htop", "tmux"]}  # Conda packages

print("[tools]")
for repo in RELEASES:
    print(f'{repo.split("/")[1]} = "github:{repo}"')
for machine, packages in MACHINES.items():
    print(f"\n[environments.{machine}.tools]")
    for package in packages:
        print(f'{package} = "conda:{package}"')
