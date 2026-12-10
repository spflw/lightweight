#!/bin/sh
# Install lightweight standalone binary (macOS arm64/x64, Linux x64/arm64).
#
#   curl -LsSf https://raw.githubusercontent.com/spflw/lightweight/main/install.sh | sh
#
# Optional env vars:
#   LIGHTWEIGHT_VERSION=v0.1.5   install a specific release tag (default: latest)
#   BIN_DIR=~/.local/bin       target install directory (default: $HOME/.local/bin)
set -eu

REPO="spflw/lightweight"
NAME="lightweight"
VERSION="${LIGHTWEIGHT_VERSION:-latest}"
BIN_DIR="${BIN_DIR:-$HOME/.local/bin}"

os="$(uname -s)"
arch="$(uname -m)"

case "$os" in
    Darwin) os_tag="macos" ;;
    Linux)  os_tag="linux" ;;
    *)
        echo "error: unsupported OS: $os (supported: macOS, Linux)" >&2
        exit 1
        ;;
esac

case "$arch" in
    arm64|aarch64) arch_tag="arm64" ;;
    x86_64|amd64)  arch_tag="x64" ;;
    *)
        echo "error: unsupported architecture: $arch (supported: arm64, x64)" >&2
        exit 1
        ;;
esac

artifact="${NAME}-${os_tag}-${arch_tag}"
if [ "$VERSION" = "latest" ]; then
    base_url="https://github.com/${REPO}/releases/latest/download"
else
    base_url="https://github.com/${REPO}/releases/download/${VERSION}"
fi

download() {
    url="$1"
    out="$2"
    if command -v curl >/dev/null 2>&1; then
        curl -fLsS "$url" -o "$out"
    elif command -v wget >/dev/null 2>&1; then
        wget -qO "$out" "$url"
    else
        echo "error: neither curl nor wget is installed" >&2
        exit 1
    fi
}

tmp_dir="$(mktemp -d)"
trap 'rm -rf "$tmp_dir"' EXIT

echo "Downloading ${artifact} (${VERSION})..."
download "${base_url}/${artifact}" "${tmp_dir}/${NAME}"

if download "${base_url}/SHA256SUMS.txt" "${tmp_dir}/SHA256SUMS.txt" 2>/dev/null; then
    expected="$(awk -v f="$artifact" '$2 == f { print $1 }' "${tmp_dir}/SHA256SUMS.txt")"
    if [ -n "$expected" ]; then
        if command -v sha256sum >/dev/null 2>&1; then
            actual="$(sha256sum "${tmp_dir}/${NAME}" | awk '{ print $1 }')"
        elif command -v shasum >/dev/null 2>&1; then
            actual="$(shasum -a 256 "${tmp_dir}/${NAME}" | awk '{ print $1 }')"
        else
            actual=""
        fi
        if [ -n "$actual" ] && [ "$actual" != "$expected" ]; then
            echo "error: SHA256 mismatch for ${artifact}" >&2
            echo "  expected: $expected" >&2
            echo "  actual:   $actual" >&2
            exit 1
        fi
    fi
fi

mkdir -p "$BIN_DIR"
install_path="${BIN_DIR}/${NAME}"
mv "${tmp_dir}/${NAME}" "$install_path"
chmod +x "$install_path"

if [ "$os_tag" = "macos" ] && command -v xattr >/dev/null 2>&1; then
    xattr -d com.apple.quarantine "$install_path" 2>/dev/null || true
fi

echo
echo "${NAME} installed to ${install_path}"
case ":$PATH:" in
    *":$BIN_DIR:"*) ;;
    *)
        echo
        echo "Add ${BIN_DIR} to your PATH:"
        echo "  export PATH=\"${BIN_DIR}:\$PATH\""
        ;;
esac
echo
echo "Quick start:"
echo "  ${NAME} login                           # Sign in or add API keys"
echo "  cd your/project && ${NAME}              # Interactive CLI"
echo "  ${NAME} web                             # Browser UI"
echo "  ${NAME} --system-prompt ./prompt.md     # Custom system prompt from file"
