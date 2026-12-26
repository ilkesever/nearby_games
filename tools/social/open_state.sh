#!/bin/sh
# Clones the `social` branch into $1, ready to push. Needs GH_TOKEN and GITHUB_REPOSITORY.
set -eu
git init --quiet --initial-branch=social "$1"
cd "$1"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git remote add origin "https://x-access-token:$GH_TOKEN@github.com/$GITHUB_REPOSITORY"
# A missing branch must stop the run: starting empty would post everything again.
git fetch --quiet --depth=1 origin social
git reset --quiet --hard FETCH_HEAD
