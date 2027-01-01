# bundle-nix-app: makes a Nix-built app folder self-contained, to install
# it on a tablet without Nix. Copies SRC to DEST, then the libraries its
# programs and libraries need (from the Nix store, glibc included) into
# DEST/lib, and points them there: programs run with DEST/lib's dynamic
# linker, at PREFIX/lib (the folder's path once installed), and every
# ELF file finds its libraries relative to itself.
#
#   bundle-nix-app [--add STORE_PATH:REL]... [--lib NAME]... SRC DEST PREFIX
#
#   --add PATH:REL  also copies PATH (a file or folder) to DEST/REL
#   --lib FILE      also bundles a library the programs dlopen, and what it
#                   needs (a path in the store)
#
# Prints the files that still name store paths (data a program looks for
# at a fixed path), which the app must then find otherwise.
set -euo pipefail

adds=() libs=()
while [ $# -gt 3 ]; do
    case "$1" in
        --add) adds+=("$2"); shift 2 ;;
        --lib) libs+=("$2"); shift 2 ;;
        *) break ;;
    esac
done
[ $# -eq 3 ] || { echo "usage: bundle-nix-app [--add PATH:REL]... [--lib FILE]... SRC DEST PREFIX" >&2; exit 2; }
src=$1 dest=$2 prefix=$3

mkdir -p "$dest"
cp -rL --no-preserve=ownership "$src"/. "$dest"/
for a in "${adds[@]}"; do
    mkdir -p "$dest/$(dirname "${a#*:}")"
    cp -rL --no-preserve=ownership "${a%%:*}" "$dest/${a#*:}"
done
chmod -R u+w "$dest"
mkdir -p "$dest/lib"

is_elf() { [ -f "$1" ] && [ "$(head -c 4 "$1" | od -An -c | tr -d ' ')" = '177ELF' ]; }

# The library NAME that FILE (a store path) needs, along its RUNPATH
resolve() {
    local file=$1 name=$2 dir rpath
    rpath=$(patchelf --print-rpath "$file" 2>/dev/null || true)
    IFS=: read -ra dirs <<< "$rpath"
    # Then its own folder and glibc's, as glibc's libraries have no RUNPATH
    dirs+=("$(dirname "$file")" "$glibc")
    for dir in "${dirs[@]}"; do
        dir=${dir//\$ORIGIN/$(dirname "$file")}
        [ -e "$dir/$name" ] && { readlink -f "$dir/$name"; return; }
    done
    return 1
}

# Copies what FILE (a store path) needs into DEST/lib, recursively
declare -A seen
bundle_deps() {
    local file=$1 name lib
    for name in $(patchelf --print-needed "$file" 2>/dev/null); do
        [ -n "${seen[$name]:-}" ] && continue
        seen[$name]=1
        if [ "${name#/}" != "$name" ]; then
            # Needed by its path: copied by its name (the patching below
            # makes the file need it by name)
            lib=$(readlink -f "$name")
            name=$(basename "$name")
            seen[$name]=1
            cp -L "$lib" "$dest/lib/$name"
            chmod u+w "$dest/lib/$name"
            bundle_deps "$lib"
        elif lib=$(resolve "$file" "$name"); then
            cp -L "$lib" "$dest/lib/$name"
            chmod u+w "$dest/lib/$name"
            bundle_deps "$lib"
        else
            echo "bundle-nix-app: $name, needed by $file, not found" >&2
            exit 1
        fi
    done
}

# Each ELF file copied, by its store origin: the copies lost their
# symlinks, so dependencies are resolved from the originals
origin_of() {
    local rel=${1#"$dest"/} a
    for a in "${adds[@]}"; do
        case "$rel" in "${a#*:}"|"${a#*:}"/*) echo "${a%%:*}${rel#"${a#*:}"}"; return ;; esac
    done
    readlink -f "$src/$rel"
}
elves=()
while IFS= read -r -d '' f; do
    is_elf "$f" && elves+=("$f")
done < <(find "$dest" -path "$dest/lib" -prune -o -type f -print0)

# The programs' dynamic linker, and glibc's folder
interp=""
for f in "${elves[@]}"; do
    interp=$(patchelf --print-interpreter "$(origin_of "$f")" 2>/dev/null || true)
    [ -n "$interp" ] && break
done
glibc=$(dirname "$(readlink -f "${interp:-/nonexistent}")")

for f in "${elves[@]}"; do
    bundle_deps "$(origin_of "$f")"
done
# glibc's NSS module for the tablet's users and groups (nsswitch.conf:
# compat), which glibc loads by name, from its own folder
if [ -e "$dest/lib/libc.so.6" ] && [ -e "$glibc/libnss_compat.so.2" ]; then
    libs+=("$glibc/libnss_compat.so.2")
fi
for l in "${libs[@]}"; do
    cp -L "$l" "$dest/lib/"
    chmod u+w "$dest/lib/$(basename "$l")"
    bundle_deps "$l"
done
if [ -n "$interp" ]; then
    cp -L "$interp" "$dest/lib/"
    chmod u+w "$dest/lib/$(basename "$interp")"
fi

# Points every ELF file at DEST/lib, and programs at its dynamic linker
while IFS= read -r -d '' f; do
    is_elf "$f" || continue
    [ "$(basename "$f")" = "$(basename "${interp:-none}")" ] && continue
    rel=$(realpath --relative-to="$(dirname "$f")" "$dest/lib")
    for n in $(patchelf --print-needed "$f"); do
        [ "${n#/}" != "$n" ] && patchelf --replace-needed "$n" "$(basename "$n")" "$f"
    done
    if patchelf --print-interpreter "$f" >/dev/null 2>&1; then
        patchelf --set-interpreter "$prefix/lib/$(basename "$interp")" "$f"
    fi
    if [ -n "$(patchelf --print-needed "$f")" ]; then
        patchelf --set-rpath "\$ORIGIN/$rel" "$f"
    fi
done < <(find "$dest" -type f -print0)

grep -rl /nix/store "$dest" | sed "s|^$dest/|bundle-nix-app: names store paths: |" >&2 || true
