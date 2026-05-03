import os
import time
import json
import http.client
import sys
import traceback
from urllib.parse import urlparse
from dotenv import load_dotenv

# 加载环境变量
load_dotenv(dotenv_path=r"D:\课程\人工智能提示\AI MODEL\env.env")

BASE_URL = os.getenv("BASE_URL")
API_KEY = os.getenv("API_KEY")
MODEL = os.getenv("MODEL")

if not all([BASE_URL, API_KEY, MODEL]):
    raise ValueError("请在 .env 文件中配置 BASE_URL、API_KEY 和 MODEL 环境变量")

# 工具函数
def list_files(directory):
    """列出目录下的文件及其属性"""
    try:
        files = []
        for filename in os.listdir(directory):
            filepath = os.path.join(directory, filename)
            if os.path.isfile(filepath):
                stat = os.stat(filepath)
                files.append({
                    "name": filename,
                    "size": stat.st_size,
                    "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(stat.st_mtime))
                })
        return {"status": "success", "files": files}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def rename_file(directory, old_name, new_name):
    """修改文件名称"""
    try:
        old_path = os.path.join(directory, old_name)
        new_path = os.path.join(directory, new_name)
        os.rename(old_path, new_path)
        return {"status": "success", "message": f"文件已重命名为 {new_name}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def delete_file(directory, filename):
    """删除文件"""
    try:
        filepath = os.path.join(directory, filename)
        os.remove(filepath)
        return {"status": "success", "message": f"文件已删除"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def create_file(directory, filename, content):
    """创建文件并写入内容"""
    try:
        filepath = os.path.join(directory, filename)
        os.makedirs(directory, exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        return {"status": "success", "message": f"文件已创建"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def read_file(directory, filename):
    """读取文件内容"""
    try:
        filepath = os.path.join(directory, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        return {"status": "success", "content": content}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# 工具定义
tools = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "列出目录下的文件及其属性（大小、修改时间）",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "要列出文件的目录路径"
                    }
                },
                "required": ["directory"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "rename_file",
            "description": "修改文件名称",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "文件所在的目录路径"
                    },
                    "old_name": {
                        "type": "string",
                        "description": "原文件名称"
                    },
                    "new_name": {
                        "type": "string",
                        "description": "新文件名称"
                    }
                },
                "required": ["directory", "old_name", "new_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_file",
            "description": "删除文件",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "文件所在的目录路径"
                    },
                    "filename": {
                        "type": "string",
                        "description": "要删除的文件名称"
                    }
                },
                "required": ["directory", "filename"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_file",
            "description": "创建文件并写入内容",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "要创建文件的目录路径"
                    },
                    "filename": {
                        "type": "string",
                        "description": "要创建的文件名称"
                    },
                    "content": {
                        "type": "string",
                        "description": "要写入文件的内容"
                    }
                },
                "required": ["directory", "filename", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文件内容",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "文件所在的目录路径"
                    },
                    "filename": {
                        "type": "string",
                        "description": "要读取的文件名称"
                    }
                },
                "required": ["directory", "filename"]
            }
        }
    }
]

# 系统提示词
system_prompt = """你是一个智能助手，具有以下工具调用能力：

1. list_files(directory): 列出目录下的文件及其属性
2. rename_file(directory, old_name, new_name): 修改文件名称
3. delete_file(directory, filename): 删除文件
4. create_file(directory, filename, content): 创建文件并写入内容
5. read_file(directory, filename): 读取文件内容

当用户的请求需要使用这些工具时，请生成工具调用请求。
当收到工具执行结果后，请将结果以自然语言形式总结给用户。
"""

def calculate_context_length(messages):
    """计算聊天上下文长度（粗略估算）"""
    total_length = 0
    for msg in messages:
        if msg["role"] != "system":
            total_length += len(msg.get("content", "") or "")
    return total_length

def count_conversation_turns(messages):
    """计算对话轮数（用户和助手的交替，不包括system和tool）"""
    turns = 0
    for msg in messages:
        if msg["role"] in ["user", "assistant"]:
            turns += 1
    return turns

def summarize_messages(messages, preserved_ratio=0.3):
    """
    对聊天记录进行压缩
    - preserved_ratio: 最后保留的比例
    - 前面的内容进行压缩总结
    """
    non_system_messages = [msg for msg in messages if msg["role"] != "system"]

    if len(non_system_messages) <= 2:
        return messages

    preserved_count = int(len(non_system_messages) * preserved_ratio)
    messages_to_summarize = non_system_messages[:-preserved_count] if preserved_count > 0 else non_system_messages
    preserved_messages = non_system_messages[-preserved_count:] if preserved_count > 0 else []

    summary_prompt = """请将以下聊天记录进行压缩总结，保留关键信息和核心内容，以便后续对话可以继续进行。

聊天记录格式：
"""

    for msg in messages_to_summarize:
        role = "用户" if msg["role"] == "user" else "助手"
        content = msg.get("content", "") or ""
        summary_prompt += f"\n{role}：{content}"

    summary_prompt += "\n\n请生成压缩后的聊天记录摘要，格式如下：\n[聊天摘要]：<这里是对聊天内容的总结，保留关键信息和重要上下文>"

    parsed = urlparse(BASE_URL)
    host = parsed.netloc
    endpoint = "/v1/chat/completions"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }

    summary_data = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "你是一个聊天记录压缩助手，请按照要求总结聊天记录。"},
            {"role": "user", "content": summary_prompt}
        ],
        "stream": False,
        "max_tokens": 1000
    }

    try:
        if parsed.scheme == "https":
            conn = http.client.HTTPSConnection(host)
        else:
            conn = http.client.HTTPConnection(host)

        conn.request("POST", endpoint, body=json.dumps(summary_data), headers=headers)
        resp = conn.getresponse()
        result = json.loads(resp.read().decode())
        conn.close()

        summary_content = result["choices"][0]["message"]["content"]

        new_messages = [
            {"role": "system", "content": system_prompt},
            {"role": "assistant", "content": f"[聊天摘要] {summary_content}"}
        ]
        new_messages.extend(preserved_messages)

        print(f"\n[系统] 聊天记录已压缩（{len(messages_to_summarize)}轮 -> 摘要），当前上下文长度: {calculate_context_length(new_messages)}")
        return new_messages

    except Exception as e:
        print(f"\n[系统] 聊天记录压缩失败: {str(e)}")
        return messages

def should_summarize(messages, max_turns=5, max_length=3000):
    """判断是否需要触发聊天记录压缩"""
    turns = count_conversation_turns(messages)
    length = calculate_context_length(messages)
    return turns > max_turns or length > max_length

def send_to_llm(messages, tools, stream=True):
    """发送请求到 LLM"""
    parsed = urlparse(BASE_URL)
    host = parsed.netloc
    endpoint = "/v1/chat/completions"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }

    data = {
        "model": MODEL,
        "messages": messages,
        "tools": tools,
        "stream": stream
    }

    if parsed.scheme == "https":
        conn = http.client.HTTPSConnection(host)
    else:
        conn = http.client.HTTPConnection(host)

    conn.request("POST", endpoint, body=json.dumps(data), headers=headers)
    resp = conn.getresponse()

    return conn, resp

def process_stream_response(resp):
    """处理流式响应"""
    full_response = ""
    tool_calls = []

    for line in resp:
        line = line.decode('utf-8').strip()
        if not line or line == "data: [DONE]":
            continue

        if line.startswith("data: "):
            line = line[6:]

        try:
            chunk = json.loads(line)
            if "choices" in chunk:
                choice = chunk["choices"][0]
                if "delta" in choice:
                    delta = choice["delta"]
                    if "content" in delta:
                        content = delta["content"]
                        print(content, end="", flush=True)
                        full_response += content
                    elif "tool_calls" in delta:
                        tool_calls.extend(delta["tool_calls"])
        except json.JSONDecodeError:
            pass

    return full_response, tool_calls

def execute_tool_call(function_name, arguments):
    """执行工具调用"""
    if function_name == "list_files":
        return list_files(arguments["directory"])
    elif function_name == "rename_file":
        return rename_file(arguments["directory"], arguments["old_name"], arguments["new_name"])
    elif function_name == "delete_file":
        return delete_file(arguments["directory"], arguments["filename"])
    elif function_name == "create_file":
        return create_file(arguments["directory"], arguments["filename"], arguments["content"])
    elif function_name == "read_file":
        return read_file(arguments["directory"], arguments["filename"])
    else:
        return {"status": "error", "message": f"未知工具: {function_name}"}

def run_chat():
    """运行聊天客户端"""
    messages = [
        {"role": "system", "content": system_prompt}
    ]

    print("欢迎使用 AI 聊天助手（支持聊天记录压缩）！")
    print("输入 'exit' 或按 Ctrl+C 退出")
    print("当聊天超过5轮或上下文超过3k字符时，将自动压缩聊天记录")
    print("=" * 50)

    while True:
        try:
            user_input = input("\n你: ")

            if user_input.strip().lower() == 'exit':
                print("再见！")
                break

            messages.append({"role": "user", "content": user_input})

            if should_summarize(messages, max_turns=5, max_length=3000):
                print("\n[系统] 检测到聊天记录过长，正在压缩...")
                messages = summarize_messages(messages, preserved_ratio=0.3)

            print("\nAI: ", end="", flush=True)

            conn, resp = send_to_llm(messages, tools, stream=True)
            full_response, tool_calls = process_stream_response(resp)
            conn.close()
 
            if tool_calls:
                for tool_call in tool_calls:
                    function_name = tool_call["function"]["name"]
                    arguments = json.loads(tool_call["function"]["arguments"])

                    print(f"\n[工具调用] {function_name}")

                    result = execute_tool_call(function_name, arguments)

                    messages.append({
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [{
                            "id": tool_call["id"],
                            "type": "function",
                            "function": {
                                "name": function_name,
                                "arguments": json.dumps(arguments)
                            }
                        }]
                    })

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call["id"],
                        "name": function_name,
                        "content": json.dumps(result)
                    })

                    print("\nAI: ", end="", flush=True)

                    conn, resp = send_to_llm(messages, tools, stream=True)
                    tool_response, _ = process_stream_response(resp)
                    conn.close()

                    messages.append({"role": "assistant", "content": tool_response})
            else:
                messages.append({"role": "assistant", "content": full_response})

        except KeyboardInterrupt:
            print("\n再见！")
            break
        except Exception as e:
            print(f"\n错误: {str(e)}") 
            traceback.print_exc()
            continue

if __name__ == "__main__":
    run_chat()
 