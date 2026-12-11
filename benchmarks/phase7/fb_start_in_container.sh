# Runs inside a FeatureBench image. Reproduces featurebench 0.3.0 infer/runtime.py _initialize_level1
# (steps 1-3, 5, 6; step 4 env fixes apply only to mlflow), then writes a tar of the committed tree to stdout.
# Args: $1 = F2P test file path relative to /testbed. Mask patch is read from /tmp/mask.patch.
set -e
exec 3>&1 1>&2
cd /testbed
rm -rf /testbed/*
cp -r /root/my_repo/* /testbed/
git apply --whitespace=fix /tmp/mask.patch
rm -f -- "$1"
find . -type d -name __pycache__ -prune -exec rm -rf -- {} +
find . -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete
rm -rf .git
git init -q
git -c user.email=fb@bench.com -c user.name=FeatureBench add -A
git -c user.email=fb@bench.com -c user.name=FeatureBench commit -q -m "Initial commit for FeatureBench evaluation" --allow-empty
echo "in-container tree: $(git rev-parse HEAD^{tree})"
echo "ignored-but-present (top 30):"; git status --porcelain --ignored | head -30
git ls-files -z | tar --null --no-recursion -T - -cf - >&3
