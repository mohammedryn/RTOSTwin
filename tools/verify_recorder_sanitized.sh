#!/usr/bin/env bash
# Linux host-only ASan/UBSan checks; never executes target firmware.
set -euo pipefail
task_repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
task_output="$task_repo_root/build/recorder-sanitized"
task_cc="${CC:-gcc}"
mkdir -p -- "$task_output"
task_sources=(
  sdk/src/core/lifecycle.c sdk/src/core/config.c sdk/src/core/stats.c
  sdk/src/core/transfer.c sdk/src/core/clock.c sdk/src/core/clock32.c sdk/src/core/poll.c
  sdk/src/recording/ring.c sdk/src/recording/recorder.c
  sdk/src/protocol/v2_encoder.c sdk/src/protocol/v2_framer.c sdk/src/protocol/metadata.c
)
cd -- "$task_repo_root"
for task_suite in recorder overflow preemption record_epochs frame_builder metadata v2_protocol poll; do
  task_test_sources=("tests/unit/test_$task_suite.c")
  if [[ "$task_suite" != preemption && "$task_suite" != poll ]]; then
    task_test_sources+=(tests/unit/fakes/fake_port.c)
  fi
  "$task_cc" -std=c99 -g -O1 -Wall -Wextra -Werror \
    -fsanitize=address,undefined -fno-omit-frame-pointer \
    -Isdk/include -Isdk/src -Isdk/src/core -Isdk/src/recording -Itests/unit \
    "${task_sources[@]}" "${task_test_sources[@]}" -o "$task_output/$task_suite"
  ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=halt_on_error=1 "$task_output/$task_suite"
  echo "ASan/UBSan $task_suite PASS"
done
