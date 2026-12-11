#!/bin/sh
cd ~/Projects/phase7-bench
S1=SWE-bench_Pro-os/v2/tasks/instance_ansible__ansible-0fd88717c953b92ed8a50495d55e630eb5d59166-vba6da65a0f3baefda7a058ebbd0a8dcafb8512f5
S2=SWE-bench_Pro-os/v2/tasks/instance_ansible__ansible-185d41031660a676c43fbb781cd1335902024bfe-vba6da65a0f3baefda7a058ebbd0a8dcafb8512f5
for j in "S1 nop $S1" "S2 oracle $S2" "S2 nop $S2"; do
  set -- $j
  s=$(date +%s)
  .venv-pro/bin/harbor run -p $3 -e docker -a $2 -n 1 -o evals/pro --job-name $1-$2 > evals/pro/$1-$2.log 2>&1
  echo "$1-$2 exit=$? wall=$(( $(date +%s) - s ))s" >> evals/pro/walltimes.txt
done
