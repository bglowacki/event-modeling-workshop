#!/usr/bin/env bash
# Build one package per skill, for adding a single skill to claude.ai (the whole plugin needs none of this: see README).
# An uploaded skill can't reach files outside its own folder, so each package bundles a copy of
# reference/ and rewrites ../../reference/ links to reference/.
# Usage: scripts/build-claude-ai-zips.sh [zip|skill]   the packages' extension; both are zip files
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
out="$root/dist"
ext="${1:-zip}"
rm -rf "$out" && mkdir -p "$out"
for dir in "$root"/skills/*/; do
  name="$(basename "$dir")"
  tmp="$(mktemp -d)"
  cp -R "$dir" "$tmp/$name"
  cp -R "$root/reference" "$tmp/$name/reference"
  # The review skill briefs its reviewer from agents/, which claude.ai can only reach inside the zip.
  if [ "$name" = "event-model-review" ]; then cp -R "$root/agents" "$tmp/$name/agents"; fi
  find "$tmp/$name" -name __pycache__ -type d -prune -exec rm -rf {} +
  find "$tmp/$name" -maxdepth 1 -name '*.md' -exec sed -i.bak 's#\.\./\.\./reference/#reference/#g' {} \;
  sed -i.bak 's#(\.\./examples/#(https://github.com/bglowacki/event-modeling-workshop/tree/main/examples/#g' "$tmp/$name"/reference/*.md
  find "$tmp/$name" -name '*.bak' -delete
  (cd "$tmp" && zip -qr "$out/$name.zip" "$name")
  if [ "$ext" != zip ]; then mv "$out/$name.zip" "$out/$name.$ext"; fi
  rm -rf "$tmp"
  echo "built dist/$name.$ext"
done
