#!/bin/sh
systemctl --user daemon-reload
systemctl --user enable --now backup.timer
