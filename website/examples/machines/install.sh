#!/bin/sh
# Set up a new machine. The argument is the environment to apply.
set -eu
curl -fsSL https://gripsack.dev/install.sh | sh
[ -d ~/dotfiles ] || git clone --depth 1 https://github.com/YOU/dotfiles ~/dotfiles
cd ~/dotfiles && exec ~/.local/bin/grip apply "$@" --locked --yes --take-over
