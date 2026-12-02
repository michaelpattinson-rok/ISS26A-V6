#!/bin/sh
set -eu

tool_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
workspace=$(CDPATH='' cd -- "$tool_dir/../.." && pwd -P)
v5="$workspace/PCB's/V5"
project="$workspace/ISS Main/ISS26-v1-Electrical-Mechanical-main 2"
base="$project/Reviews/FDS1010-Uncooled-Return-20261015/Performance-Plan-20261018"
release="$base/RELEASE-R45-20261112"
firmware="$project/Software/FDS1010-RP2354A-firmware/fw_v4p21_syncdefer_20261118"
image=iss-r45-v5-verification:kicad-10.0.8

case "${1:-}" in
    build)
        test "$#" -eq 1
        exec docker build -t "$image" "$tool_dir"
        ;;
    run)
        shift
        if [ "$#" -gt 1 ] || { [ "$#" -eq 1 ] && [ "$1" != "--skip-main-refill" ]; }; then
            echo "Usage: $0 build | run [--skip-main-refill]" >&2
            exit 2
        fi
        ;;
    *)
        echo "Usage: $0 build | run [--skip-main-refill]" >&2
        exit 2
        ;;
esac

for input in "$v5/R45 Main KiCad/R45_owner_routed.kicad_pro" \
             "$v5/R45 Half PCB/half_freeze5c.kicad_pro" \
             "$release/ORDER-PANELS-D99-20261119/PANEL_P1_gerbers_JLC.zip"; do
    if [ ! -r "$input" ]; then
        printf 'Missing input: %s\n' "$input" >&2
        exit 2
    fi
done

image_id=$(docker image inspect --format '{{.Id}}' "$image")
mkdir -p "$tool_dir/Runs"
results=$(mktemp -d "$tool_dir/Runs/$(date +%F).XXXXXX")
printf 'Run reports: %s\n' "$results"
printf '%s\n' "$image_id" > "$results/image-id.txt"

docker_status=0
run_container() {
    docker run --rm --init --pull never --network none --read-only \
    --cap-drop ALL --security-opt no-new-privileges \
    -e MALLOC_ARENA_MAX=2 --memory 1664m --memory-swap 1664m --cpus 3 \
    --user "$(id -u):$(id -g)" --tmpfs /tmp:rw,nosuid,nodev,size=512m,mode=1777 \
    --mount "type=bind,source=$tool_dir,target=/tool,readonly" \
    --mount "type=bind,source=$v5/R45 Main KiCad,target=/input/main,readonly" \
    --mount "type=bind,source=$v5/R45 Half PCB,target=/input/half,readonly" \
    --mount "type=bind,source=$release,target=/release,readonly" \
    --mount "type=bind,source=$base/HALF-RECOVERY-20261117,target=/recovery,readonly" \
    --mount "type=bind,source=$base/FAB-PACKAGE-20261112/tools,target=/fab-tools,readonly" \
    --mount "type=bind,source=$firmware,target=/firmware,readonly" \
    --mount "type=bind,source=$workspace/Docker/R45,target=/r45,readonly" \
    --mount "type=bind,source=$results,target=/results" \
        "$image_id" "$@"
}

run_container || docker_status=$?
if [ ! -f "$results/completed.txt" ] || [ "$docker_status" -gt 2 ]; then
    printf 'Docker run ended before the verification completed (exit %s).\n' "$docker_status" >&2
    exit 2
fi
if [ "$#" -eq 0 ]; then
    rm "$results/completed.txt"
    docker_status=0
    run_container --main-refill || docker_status=$?
    if [ ! -f "$results/completed.txt" ] || [ "$docker_status" -gt 2 ]; then
        printf 'Mainboard refill ended early (exit %s). Other verification results are in %s.\n' \
            "$docker_status" "$results" >&2
        exit 2
    fi
fi
exit "$docker_status"
