#!/bin/sh
# 同时运行测试服务与定时调度服务；任一进程退出后结束另一个进程。
set -eu

python /code/service/scheduler.py &
scheduler_pid=$!

python /code/service/test_service.py &
service_pid=$!

shutdown() {
    kill -TERM "$scheduler_pid" "$service_pid" 2>/dev/null || true
}
trap shutdown INT TERM

while kill -0 "$scheduler_pid" 2>/dev/null && kill -0 "$service_pid" 2>/dev/null; do
    sleep 5
done

if ! kill -0 "$scheduler_pid" 2>/dev/null; then
    exited_pid=$scheduler_pid
else
    exited_pid=$service_pid
fi

wait "$exited_pid"
status=$?
shutdown
wait "$scheduler_pid" 2>/dev/null || true
wait "$service_pid" 2>/dev/null || true
exit "$status"
