import os
import time
import json
import http.client
from urllib.parse import urlparse
from dotenv import load_dotenv

load_dotenv(dotenv_path=r"D:\课程\人工智能提示\AI MODEL\env.env")

BASE_URL = os.getenv("BASE_URL")
API_KEY = os.getenv("API_KEY")
MODEL = os.getenv("MODEL")

if not all([BASE_URL, API_KEY, MODEL]):
    raise ValueError("请在 .env 文件中配置 BASE_URL、API_KEY 和 MODEL 环境变量")

def run():
    parsed = urlparse(BASE_URL)
    host = parsed.netloc
    endpoint = "/v1/chat/completions"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }

    data = {
        "model": MODEL,
        "messages": [{"role": "user", "content": "你好，请介绍一下AI智能体"}]
    }

    start = time.time()

    if parsed.scheme == "https":
        conn = http.client.HTTPSConnection(host)
    else:
        conn = http.client.HTTPConnection(host)

    conn.request("POST", endpoint, body=json.dumps(data), headers=headers)

    # 获取响应
    resp = conn.getresponse()
    result = json.loads(resp.read().decode())
    conn.close()

    # 结束计时
    end = time.time()
    elapsed = round(end - start, 2)

    # Token 统计
    usage = result.get("usage", {})
    prompt_tokens = usage.get("prompt_tokens", 0)
    completion_tokens = usage.get("completion_tokens", 0)
    total_tokens = usage.get("total_tokens", 0)

    # Token 速度
    token_per_sec = round(total_tokens / elapsed, 2) if elapsed > 0 else 0

    # 输出结果
    print("\n=== AI 回复 ===")
    print(result["choices"][0]["message"]["content"])

    print("\n=== 统计信息 ===")
    print(f"耗时：{elapsed} 秒")
    print(f"输入Token：{prompt_tokens}")
    print(f"输出Token：{completion_tokens}")
    print(f"总消耗Token：{total_tokens}")
    print(f"速度：{token_per_sec} token/秒")

if __name__ == "__main__":
    run()