#!/bin/sh
set -eu

base=ba9db8e75524c7f8fa9306582dc3ca1805aec6fa
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
target=${1:-.}

if [ ! -d "$target/.git" ]; then
  printf '%s\n' "Not a Git checkout: $target" >&2
  exit 2
fi

actual=$(git -C "$target" rev-parse HEAD)
if [ "$actual" != "$base" ]; then
  printf '%s\n' "Expected clean OpenCode base $base, got $actual" >&2
  exit 2
fi

if [ -n "$(git -C "$target" status --porcelain --untracked-files=all)" ]; then
  printf '%s\n' "Target checkout is not clean; refusing to apply." >&2
  exit 2
fi

gzip -dc "$script_dir/patches/opencode-v2.patch.gz" | git -C "$target" apply --check
gzip -dc "$script_dir/patches/opencode-v2.patch.gz" | git -C "$target" apply
printf '%s\n' "Ershov AI patch applied to $target"
