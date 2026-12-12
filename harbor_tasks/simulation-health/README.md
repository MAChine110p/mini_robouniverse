# Harbor 双容器连通性测试

`main` 中的 Codex 通过 Python 客户端请求 `http://simulation:8000/health`，并保存服务返回的 JSON。FastAPI 源码只进入 `simulation` 镜像，服务端口只供容器网络访问。验证器检查提交文件、实时响应和主容器内的文件隔离。这个任务的奖励只表示连通性检查结果，正式仿真评测需要从可信环境采集奖励。

在仓库根目录运行。已用 Harbor 0.28.0 和 Docker Compose 验证。

```bash
harbor run -p harbor_tasks/simulation-health -a oracle -n 1 -o jobs/harbor-smoke
harbor run -p harbor_tasks/simulation-health -a codex -m openai/gpt-6.2-sol \
  --agent-kwarg version=0.172.0 -n 1 -o jobs/harbor-smoke
```

Codex 可使用环境中的 `OPENAI_API_KEY`。如果使用本机的 Codex 登录，在 Codex 命令中加 `--agent-env CODEX_FORCE_AUTH_JSON=1`，Harbor 会将登录文件传入本次试验容器。Docker Hub 不可达时，可用 `HARBOR_SMOKE_PYTHON_IMAGE` 和 `HARBOR_SMOKE_NODE_IMAGE` 指定可访问的基础镜像。若为 Codex 设置 `HTTPS_PROXY`，把 `simulation` 加入 `NO_PROXY`，保留容器间直连。

在本次试验的 `artifacts/health-result.json` 中查看 API 回包。在试验目录的 `result.json` 中查看 `verifier_result.rewards.reward`。
