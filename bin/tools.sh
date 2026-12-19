#!/usr/bin/env bash
# Finds uv and Node.js 26. `install_tools` puts whichever is missing in .tools/, for this project
# only, so nothing else on the computer changes.

node_major=26
uv_version=0.13.8
tools=$PWD/.tools

right_node() { [[ $(node --version 2>/dev/null) == v"$node_major".* ]]; }

if ! right_node && [[ -x $tools/node/bin/node ]]; then PATH=$tools/node/bin:$PATH; fi
if ! command -v uv >/dev/null && [[ -x $tools/uv/uv ]]; then PATH=$tools/uv:$PATH; fi
export PATH

install_tools() {
    if ! command -v uv >/dev/null; then
        printf "Installing uv %s in .tools/\n" "$uv_version"
        curl -LsSf "https://astral.sh/uv/$uv_version/install.sh" |
            env UV_UNMANAGED_INSTALL="$tools/uv" sh
        PATH=$tools/uv:$PATH
    fi
    if ! right_node; then
        install_node
        PATH=$tools/node/bin:$PATH
    fi
    hash -r
}

install_node() (
    set -euo pipefail
    case $(uname -s) in
        Darwin) system=darwin ;;
        Linux) system=linux ;;
        *) printf "Install Node.js %s by hand: https://nodejs.org\n" "$node_major" >&2; exit 1 ;;
    esac
    case $(uname -m) in
        arm64 | aarch64) machine=arm64 ;;
        *) machine=x64 ;;
    esac
    from=https://nodejs.org/dist/latest-v$node_major.x
    download=$(mktemp -d)
    trap 'rm -rf "$download"' EXIT
    cd "$download"
    curl -fsSLO "$from/SHASUMS256.txt"
    line=$(grep -E "node-v[0-9.]+-$system-$machine\.tar\.gz$" SHASUMS256.txt)
    archive=${line##* }
    printf "Installing %s in .tools/\n" "${archive%.tar.gz}"
    curl -fsSLO "$from/$archive"
    if command -v shasum >/dev/null; then
        shasum -a 256 -c - <<<"$line" >/dev/null
    else
        sha256sum -c - <<<"$line" >/dev/null
    fi
    rm -rf "$tools/node"
    mkdir -p "$tools/node"
    tar -xzf "$archive" -C "$tools/node" --strip-components=1
)
