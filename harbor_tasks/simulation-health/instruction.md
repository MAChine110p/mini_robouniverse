在 agent 容器中使用 Python 调用仿真服务的 `GET /health` 接口。
从 `ROBOT_API_URL` 读取服务 URL，并使用 `/app/robot_api.py` 作为客户端。
将服务返回的 JSON 对象保存到 `/app/health-result.json`。
