#!/usr/bin/env bash
# Create a new Android owner keystore interactively, without putting passwords
# in files, shell history or command arguments.
#
# Usage: scripts/create_android_keystore.sh [path]
# Default path: $HOME/taxora-release.p12 (outside the repository).
# The script refuses to overwrite an existing file and refuses a path inside
# the Taxora repository.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: scripts/create_android_keystore.sh [path]

Create a new owner signing keystore with keytool. keytool prompts for the
keystore password, key password and certificate name; this script never reads
or stores those passwords.

The default path is $HOME/taxora-release.p12. The path must be outside the
Taxora repository and must not already exist.

After the keystore is created, add these four GitHub repository secrets in
Settings > Secrets and variables > Actions:
  TAXORA_KEYSTORE_BASE64   base64 encoding of the keystore file
  TAXORA_KEYSTORE_PASSWORD the keystore password entered in keytool
  TAXORA_KEY_ALIAS         the key alias entered or accepted in this script
  TAXORA_KEY_PASSWORD      the key password entered in keytool

Keep an offline backup of the keystore and both passwords. A lost key blocks
in-place Android updates.
EOF
}

case "${1:-}" in
  -h|--help) usage; exit 0 ;;
esac
if [ "$#" -gt 1 ]; then
  usage >&2
  exit 2
fi

KEYSTORE="${1:-${HOME:-/root}/taxora-release.p12}"
KEYTOOL="${KEYTOOL:-keytool}"

PARENT="$(dirname "$KEYSTORE")"
if [ ! -d "$PARENT" ]; then
  echo "The parent directory does not exist: $PARENT" >&2
  echo "Create it first, then run this script again." >&2
  exit 1
fi
if [ ! -w "$PARENT" ]; then
  echo "The parent directory is not writable: $PARENT" >&2
  exit 1
fi
PARENT_REAL="$(cd "$PARENT" && pwd -P)"
TARGET="$PARENT_REAL/$(basename "$KEYSTORE")"

REPO_ROOT="$(git -C "$(dirname "${BASH_SOURCE[0]}")/.." rev-parse --show-toplevel 2>/dev/null || true)"
if [ -n "$REPO_ROOT" ]; then
  REPO_REAL="$(cd "$REPO_ROOT" && pwd -P)"
  case "$TARGET" in
    "$REPO_REAL"/*)
      echo "Refusing to create an owner keystore inside the repository: $TARGET" >&2
      echo "Choose a path outside the repository, for example \$HOME/taxora-release.p12." >&2
      exit 1
      ;;
  esac
fi

if [ -e "$TARGET" ] || [ -L "$TARGET" ]; then
  echo "Refusing to overwrite an existing file: $TARGET" >&2
  echo "Move or back up the existing keystore first." >&2
  exit 1
fi

if ! command -v "$KEYTOOL" >/dev/null 2>&1; then
  echo "keytool was not found. Install Java 17 (which includes keytool) and run this script again." >&2
  exit 1
fi

printf 'Key alias [taxora]: '
IFS= read -r ALIAS_INPUT || true
ALIAS="${ALIAS_INPUT:-taxora}"
if ! printf '%s' "$ALIAS" | grep -Eq '^[A-Za-z0-9_.-]+$'; then
  echo "The alias must use only letters, digits, underscore, period or hyphen." >&2
  exit 1
fi

umask 077
TMPDIR="$(mktemp -d "${TMPDIR:-/tmp}/taxora-keystore.XXXXXXXX")"
cleanup() {
  rm -rf "$TMPDIR"
}
trap cleanup EXIT
TMPSTORE="$TMPDIR/owner.p12"

echo "keytool will now prompt for the keystore password, key password and certificate name."
echo "Passwords are typed at the keytool prompt and are not saved by this script."
"$KEYTOOL" -genkeypair -v -storetype PKCS12 -keystore "$TMPSTORE" -alias "$ALIAS" \
  -keyalg RSA -keysize 4096 -validity 10000

if [ ! -s "$TMPSTORE" ]; then
  echo "keytool did not create a non-empty keystore; nothing was saved." >&2
  exit 1
fi

if [ -e "$TARGET" ] || [ -L "$TARGET" ]; then
  echo "Refusing to overwrite an existing file: $TARGET" >&2
  exit 1
fi
chmod 600 "$TMPSTORE"
mv "$TMPSTORE" "$TARGET"
chmod 600 "$TARGET"
trap - EXIT
rm -rf "$TMPDIR"

cat <<EOF
Owner keystore created: $TARGET
File permissions: 600 (read/write by the owner only)

Add these four repository secrets in GitHub > Settings > Secrets and variables > Actions:
  TAXORA_KEYSTORE_BASE64    base64 encoding of $TARGET
  TAXORA_KEYSTORE_PASSWORD  the keystore password you entered in keytool
  TAXORA_KEY_ALIAS          $ALIAS
  TAXORA_KEY_PASSWORD       the key password you entered in keytool

To get the base64 value on Linux, run: base64 -w0 "$TARGET"
On macOS, run: base64 -i "$TARGET" | tr -d '\\n'
Paste the output only into the GitHub secret field; do not commit it or save it in a file.
Keep an offline backup of the keystore and both passwords. A lost key blocks in-place updates.
EOF
