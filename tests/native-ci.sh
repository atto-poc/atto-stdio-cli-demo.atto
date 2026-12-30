#!/usr/bin/env bash
# Build each actual source variant from an exact public compiler/runtime tree.
set -euo pipefail

verify_checkout() {
    local directory="$1" revision="$2" tree="$3"
    test "$(git -C "$directory" rev-parse HEAD)" = "$revision"
    test "$(git -C "$directory" rev-parse 'HEAD^{tree}')" = "$tree"
    test -z "$(git -C "$directory" status --porcelain)"
}

fetch_exact() {
    local repository="$1" revision="$2" tree="$3" destination="$4"
    git init -q "$destination"
    git -C "$destination" remote add origin "https://github.com/atto-lang/$repository.git"
    git -C "$destination" fetch -q --depth=1 origin "$revision"
    git -C "$destination" checkout -q --detach FETCH_HEAD
    verify_checkout "$destination" "$revision" "$tree"
}

cd "$GITHUB_WORKSPACE"
demo_tree="$(git rev-parse 'HEAD^{tree}')"
verify_checkout "$GITHUB_WORKSPACE" "$DEMO_REVISION" "$demo_tree"
printf 'demo=%s tree=%s\n' "$DEMO_REVISION" "$demo_tree"

compiler_root="$RUNNER_TEMP/compiler"
runtime_root="$compiler_root"
output="$RUNNER_TEMP/stdio-cli"
mkdir -p "$output"
fetch_exact "$COMPILER_REPOSITORY" "$COMPILER_REVISION" "$COMPILER_TREE" "$compiler_root"
printf 'compiler=%s revision=%s tree=%s\n' "$COMPILER_REPOSITORY" "$COMPILER_REVISION" "$COMPILER_TREE"

if [[ "$BACKEND" == cranelift || "$BACKEND" == llvm ]]; then
    runtime_root="$RUNNER_TEMP/runtime"
    fetch_exact atto-source.llvm "$RUNTIME_REVISION" "$RUNTIME_TREE" "$runtime_root"
else
    RUNTIME_REVISION="$COMPILER_REVISION"
    RUNTIME_TREE="$COMPILER_TREE"
fi
printf 'runtime=%s tree=%s\n' "$RUNTIME_REVISION" "$RUNTIME_TREE"

sudo apt-get update
sudo apt-get install -y --no-install-recommends libsqlite3-dev

case "$BACKEND" in
    cranelift)
        (cd "$compiler_root" && cargo build --locked --bin orescranelift)
        compiler="$compiler_root/target/debug/orescranelift"
        ;;
    llvm)
        (cd "$compiler_root" && cargo build --locked --manifest-path nominal-compiler/Cargo.toml --bin atto-llvm)
        compiler="$compiler_root/nominal-compiler/target/debug/atto-llvm"
        ;;
    net)
        (cd "$compiler_root" && dotnet run --project verification/Ores.Net.Tests -c Release)
        ;;
    *) echo "Unknown backend: $BACKEND" >&2; exit 2 ;;
esac

# Restrict these flags to actual demo compilation and execution. The compiler
# repositories' own tests also cover sources from the compatibility profile.
export ATTO_REQUIRE_EXPLICIT_SUPERVISOR=1 ATTO_WORKERS_MAX_CHILDREN=6
variants=(select select-plan actors tasks rx functional flow actor_pipeline batched)
for variant in "${variants[@]}"; do
    source="$GITHUB_WORKSPACE/src/$variant.atto"
    target="$output/$variant"
    mkdir -p "$target"
    printf 'COMPILING variant=%s source=%s\n' "$variant" "$source"
    sha256sum "$source"
    case "$BACKEND" in
        cranelift)
            "$compiler" check-nominal-source-v1 "$source"
            "$compiler" emit-hosted-nominal-object-v1 "$source" > "$target/guest.o"
            bash "$runtime_root/scripts/build-native-source-cli.sh" "$target/guest.o" "$target/native"
            binary="$target/native/native-cli"
            ;;
        llvm)
            "$compiler" --check-nominal-source-v1 "$source"
            "$compiler" --emit-nominal-llvm-v1 "$source" -o "$target/guest.ll"
            clang -O2 -x ir -c "$target/guest.ll" -o "$target/guest.o"
            bash "$runtime_root/scripts/build-native-source-cli.sh" "$target/guest.o" "$target/native"
            binary="$target/native/native-cli"
            ;;
        net)
            (cd "$compiler_root" && python3 -B verification/build-native-source.py linux-x64 "$source" \
                --root "$GITHUB_WORKSPACE" --out "$target/native")
            binary="$target/native/AttoGuest"
            ;;
    esac

    test -x "$binary"
    file "$binary" | grep 'ELF 64-bit'
    sha256sum "$binary"
    receipt="$target/native/build-receipt.json"
    cat "$receipt"
    python3 -B - "$receipt" "$binary" "$BACKEND" \
        "$COMPILER_REVISION" "$COMPILER_TREE" "$RUNTIME_REVISION" "$RUNTIME_TREE" <<'PY'
import hashlib
import json
from pathlib import Path
import sys

receipt = json.loads(Path(sys.argv[1]).read_text())
binary_hash = hashlib.sha256(Path(sys.argv[2]).read_bytes()).hexdigest()
backend, revision, tree, runtime_revision, runtime_tree = sys.argv[3:]
if backend == "net":
    expected = {
        "compiler_commit": revision,
        "compiler_tree": tree,
        "compiler_worktree_clean": True,
        "native_binary_sha256": binary_hash,
    }
else:
    expected = {
        "runtime_commit": runtime_revision,
        "runtime_tree": runtime_tree,
        "runtime_dirty": False,
        "binary_sha256": binary_hash,
    }
for field, value in expected.items():
    if receipt.get(field) != value:
        raise SystemExit(f"Native build receipt mismatch: {field}")
PY

    for carriers in 1 4; do
        export ATTO_ROOT_CARRIERS="$carriers"
        # LLVM and Cranelift default to four carriers when the launcher
        # receives no flag. NativeAOT reads ATTO_ROOT_CARRIERS directly.
        command=("$binary")
        if [[ "$BACKEND" != net ]]; then
            command+=(--carriers "$carriers")
        fi
        printf 'EXECUTING variant=%s carriers=%s\n' "$variant" "$carriers"
        python3 -B tests/guest_probe.py --variant "$variant" --grant-fixtures -- "${command[@]}"
        python3 -B tests/guest_hosted_probe.py -- "${command[@]}"
        python3 -B tests/guest_quota_probe.py -- "${command[@]}"
        if [[ "$variant" == actor_pipeline ]]; then
            ATTO_WORKERS_MAX_CHILDREN=1 python3 -B tests/guest_workers_probe.py -- "${command[@]}"
            ATTO_WORKERS_MAX_CHILDREN=5 python3 -B tests/guest_workers_probe.py -- "${command[@]}"
            python3 -B tests/guest_pipeline_failure_probe.py -- "${command[@]}"
        fi
    done
done

verify_checkout "$GITHUB_WORKSPACE" "$DEMO_REVISION" "$demo_tree"
verify_checkout "$compiler_root" "$COMPILER_REVISION" "$COMPILER_TREE"
verify_checkout "$runtime_root" "$RUNTIME_REVISION" "$RUNTIME_TREE"
printf 'NATIVE_STDIO_PARITY_PASS backend=%s variants=9 carriers=1,4\n' "$BACKEND"
