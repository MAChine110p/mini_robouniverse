"""LLM 客户端与模型调用接口。"""

import os


def build_model(tool_schemas):
    """读取环境配置，返回接收消息历史的模型调用函数。"""
    model = os.getenv("LLM_MODEL", "").strip()
    deepseek_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    use_deepseek = model.startswith("deepseek-") or (not model and bool(deepseek_key))
    if use_deepseek:
        model = model or "deepseek-flash"
        if not deepseek_key:
            raise ValueError("请在终端设置 DEEPSEEK_API_KEY。")
    if not model:
        raise ValueError("请设置 LLM_MODEL 为支持工具调用的模型 ID。")
    if not use_deepseek and not os.getenv("OPENAI_API_KEY", "").strip():
        raise ValueError("请在终端设置 OPENAI_API_KEY。")

    try:
        from openai import OpenAI
    except ModuleNotFoundError as exc:
        if exc.name != "openai":
            raise
        raise ValueError("请先运行 .venv/bin/python -m pip install openai。") from exc

    if use_deepseek:
        client = OpenAI(api_key=deepseek_key, base_url="https://api.deepseek.com", timeout=30)
        request_options = {"extra_body": {"thinking": {"type": "disabled"}}}
    else:
        client = OpenAI(timeout=30)
        request_options = {"parallel_tool_calls": False}

    def ask_model(messages):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tool_schemas,
            **request_options,
        )
        return response.choices[0].message

    return ask_model
