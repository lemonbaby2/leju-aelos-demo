#!/usr/bin/env bash
# 一键推送到 Gitee + GitHub
# 用法：
#   GITEE_REPO=git@gitee.com:li-zipeng123/leju-aelos-sim.git \
#   GITHUB_REPO=git@github.com:lemonbaby2/leju-aelos-sim.git \
#   bash push_all.sh

set -e
cd "$(dirname "$0")"

if [ -n "$GITEE_REPO" ]; then
  echo "=== push Gitee ==="
  GIT_SSH_COMMAND="ssh -i ~/.ssh/gitee_lzp -o IdentitiesOnly=yes -o StrictHostKeyChecking=no" \
    git push "$GITEE_REPO" main
fi

if [ -n "$GITHUB_REPO" ]; then
  echo "=== push GitHub ==="
  git push "$GITHUB_REPO" main
fi

echo "DONE"
