#!/usr/bin/env bash
# Build one zip per skill for upload to claude.ai.
# claude.ai skills can't reach files outside their own folder, so each zip
# bundles a copy of reference/ and rewrites ../../reference/ links to reference/.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
out="$root/dist"
rm -rf "$out" && mkdir -p "$out"
for dir in "$root"/skills/*/; do
  name="$(basename "$dir")"
  tmp="$(mktemp -d)"
  cp -R "$dir" "$tmp/$name"
  cp -R "$root/reference" "$tmp/$name/reference"
  # The review skill briefs its reviewer from agents/, which claude.ai can only reach inside the zip.
  if [ "$name" = "event-model-review" ]; then cp -R "$root/agents" "$tmp/$name/agents"; fi
  find "$tmp/$name" -maxdepth 1 -name '*.md' -exec sed -i.bak 's#\.\./\.\./reference/#reference/#g' {} \;
  find "$tmp/$name" -name '*.bak' -delete
  (cd "$tmp" && zip -qr "$out/$name.zip" "$name")
  rm -rf "$tmp"
  echo "built dist/$name.zip"
done
