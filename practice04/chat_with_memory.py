import os
import time
import json
import http.client
import sys
import traceback
import subprocess
from urllib.parse import urlparse
from dotenv import load_dotenv

# 加载环境变量
load_dotenv(dotenv_path=r"D:\课程\人工智能提示\AI MODEL\env.env")

BASE_URL = os.getenv("BASE_URL")
API_KEY = os.getenv("API_KEY")
MODEL = os.getenv("MODEL")

if not all([BASE_URL, API_KEY, MODEL]):
    raise ValueError("请在 .env 文件中配置 BASE_URL、API_KEY 和 MODEL 环境变量")

# 聊天记录存储路径
CHAT_LOG_PATH = r"D:\chat-log\log.txt"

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

def search_chat_history(query):
    """搜索聊天历史记录"""
    try:
        if not os.path.exists(CHAT_LOG_PATH):
            return {"status": "success", "results": [], "message": "暂无聊天历史记录"}

        with open(CHAT_LOG_PATH, 'r', encoding='utf-8') as f:
            content = f.read()

        if not content.strip():
            return {"status": "success", "results": [], "message": "暂无聊天历史记录"}

        return {"status": "success", "content": content, "results": []}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def anythingllm_query(message):
    """使用 subprocess 调用 curl 访问 AnythingLLM API"""
    try:
        ANYTHINGLLM_API_KEY = os.getenv("ANYTHINGLLM_API_KEY")
        ANYTHINGLLM_WORKSPACE_SLUG = os.getenv("ANYTHINGLLM_WORKSPACE_SLUG")
        
        if not ANYTHINGLLM_API_KEY or not ANYTHINGLLM_WORKSPACE_SLUG:
            return {"status": "error", "message": "请在 .env 文件中配置 ANYTHINGLLM_API_KEY 和 ANYTHINGLLM_WORKSPACE_SLUG 环境变量"}
        
        url = f"http://localhost:3001/api/v1/workspace/{ANYTHINGLLM_WORKSPACE_SLUG}/chat"
        headers = [
            f"Authorization: Bearer {ANYTHINGLLM_API_KEY}",
            "Content-Type: application/json"
        ]
        
        data = {
            "message": message
        }
        
        # 构建 curl 命令
        cmd = [
            "curl",
            "-X", "POST",
            url,
            "-H", headers[0],
            "-H", headers[1],
            "-d", json.dumps(data, ensure_ascii=False)
        ]
        
        # 执行命令
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8'
        )
        
        # 检查结果
        if result.returncode != 0:
            return {"status": "error", "message": f"API 调用失败: {result.stderr}"}
        
        # 解析响应
        try:
            response = json.loads(result.stdout)
            if "response" in response:
                return {"status": "success", "response": response["response"]}
            else:
                return {"status": "error", "message": f"API 响应格式错误: {result.stdout}"}
        except json.JSONDecodeError:
            return {"status": "error", "message": f"API 响应解析失败: {result.stdout}"}
            
    except Exception as e:
        return {"status": "error", "message": str(e)}

def append_to_chat_log(entry):
    """追加聊天记录到日志文件"""
    try:
        log_dir = os.path.dirname(CHAT_LOG_PATH)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)

        with open(CHAT_LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(entry + "\n")

        return {"status": "success"}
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
    },
    {
        "type": "function",
        "function": {
            "name": "search_chat_history",
            "description": "搜索聊天历史记录，当用户用/search开头或表达查找聊天历史时调用",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "用户的搜索查询"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "anythingllm_query",
            "description": "访问 AnythingLLM 文档仓库，当用户提到文档仓库、文件仓库、仓库时调用",
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "用户的查询消息"
                    }
                },
                "required": ["message"]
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
6. search_chat_history(query): 搜索聊天历史记录
7. anythingllm_query(message): 访问 AnythingLLM 文档仓库

当用户的请求需要使用这些工具时，请生成工具调用请求。
当收到工具执行结果后，请将结果以自然语言形式总结给用户。

注意：
- 如果用户使用 /search 开头，或者表达想要查找聊天历史的意思，请调用 search_chat_history 工具。
- 如果用户提到文档仓库、文件仓库、仓库等相关词汇，请调用 anythingllm_query 工具。
"""

def calculate_context_length(messages):
    """计算聊天上下文长度"""
    total_length = 0
    for msg in messages:
        if msg["role"] != "system":
            total_length += len(msg.get("content", "") or "")
    return total_length

def count_conversation_turns(messages):
    """计算对话轮数"""
    turns = 0
    for msg in messages:
        if msg["role"] in ["user", "assistant"]:
            turns += 1
    return turns

def summarize_messages(messages, preserved_ratio=0.3):
    """对聊天记录进行压缩"""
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

def extract_key_info(messages):
    """每5次聊天提取关键信息（5W规则）"""
    extract_prompt = """请从以下聊天记录中提取关键信息，按照5W规则提取：
- Who（谁）：主要参与者
- What（做了什么事）：主要事件或动作
- When（什么时候，可选）：时间信息
- Where（在何处，可选）：地点信息
- Why（为什么，可选）：原因或目的

请以以下格式输出（多条记录用换行分隔）：
[时间戳] Who: <谁> | What: <做了什么事> | When: <什么时候> | Where: <在何处> | Why: <为什么>

如果没有找到某个字段，可以留空。

聊天记录：
"""

    for msg in messages:
        if msg["role"] == "user":
            extract_prompt += f"\n用户：{msg.get('content', '')}"
        elif msg["role"] == "assistant" and msg.get("content"):
            extract_prompt += f"\n助手：{msg.get('content', '')}"

    parsed = urlparse(BASE_URL)
    host = parsed.netloc
    endpoint = "/v1/chat/completions"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }

    extract_data = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "你是一个关键信息提取助手，请按照5W规则从聊天记录中提取关键信息。"},
            {"role": "user", "content": extract_prompt}
        ],
        "stream": False,
        "max_tokens": 1000
    }

    try:
        if parsed.scheme == "https":
            conn = http.client.HTTPSConnection(host)
        else:
            conn = http.client.HTTPConnection(host)

        conn.request("POST", endpoint, body=json.dumps(extract_data), headers=headers)
        resp = conn.getresponse()
        result = json.loads(resp.read().decode())
        conn.close()

        extracted_info = result["choices"][0]["message"]["content"]

        if extracted_info.strip():
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
            log_entry = f"[{timestamp}]\n{extracted_info}"
            append_result = append_to_chat_log(log_entry)

            if append_result["status"] == "success":
                print(f"\n[系统] 已提取并保存关键信息到聊天记录")
            else:
                print(f"\n[系统] 保存关键信息失败: {append_result.get('message')}")

        return extracted_info

    except Exception as e:
        print(f"\n[系统] 提取关键信息失败: {str(e)}")
        return None

def should_summarize(messages, max_turns=5, max_length=3000):
    """判断是否需要触发聊天记录压缩"""
    turns = count_conversation_turns(messages)
    length = calculate_context_length(messages)
    return turns > max_turns or length > max_length

def should_extract_key_info(turn_count):
    """判断是否需要提取关键信息（每5次）"""
    return turn_count > 0 and turn_count % 5 == 0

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
    current_tool_call = None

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
                        for tc in delta["tool_calls"]:
                            index = tc.get("index", 0)
                            # 确保tool_calls列表足够长
                            while len(tool_calls) <= index:
                                tool_calls.append({"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
                            
                            # 累积工具调用信息
                            if "id" in tc:
                                tool_calls[index]["id"] = tc["id"]
                            if "type" in tc:
                                tool_calls[index]["type"] = tc["type"]
                            if "function" in tc:
                                if "name" in tc["function"]:
                                    tool_calls[index]["function"]["name"] = tc["function"]["name"]
                                if "arguments" in tc["function"]:
                                    tool_calls[index]["function"]["arguments"] += tc["function"]["arguments"]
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
    elif function_name == "search_chat_history":
        return search_chat_history(arguments.get("query", ""))
    elif function_name == "anythingllm_query":
        return anythingllm_query(arguments.get("message", ""))
    else:
        return {"status": "error", "message": f"未知工具: {function_name}"}

def handle_search_request(user_input, messages):
    """处理搜索请求"""
    print("\nAI: ", end="", flush=True)

    search_result = search_chat_history(user_input)

    if search_result["status"] == "success" and search_result.get("content"):
        search_content = search_result["content"]

        search_context_prompt = f"""用户请求搜索聊天历史，以下是搜索结果：

{search_content}

请根据搜索结果回答用户的问题。如果搜索结果中没有相关信息，请告知用户。
"""

        search_messages = [
            {"role": "system", "content": "你是一个聊天历史搜索助手，请根据提供的聊天历史记录回答用户的问题。"},
            {"role": "user", "content": search_context_prompt}
        ]

        parsed = urlparse(BASE_URL)
        host = parsed.netloc
        endpoint = "/v1/chat/completions"

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}"
        }

        data = {
            "model": MODEL,
            "messages": search_messages,
            "stream": True
        }

        try:
            if parsed.scheme == "https":
                conn = http.client.HTTPSConnection(host)
            else:
                conn = http.client.HTTPConnection(host)

            conn.request("POST", endpoint, body=json.dumps(data), headers=headers)
            resp = conn.getresponse()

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
                except json.JSONDecodeError:
                    pass

            conn.close()

        except Exception as e:
            print(f"\n搜索失败: {str(e)}")

    else:
        print("抱歉，暂无聊天历史记录。")

def run_chat():
    """运行聊天客户端"""
    messages = [
        {"role": "system", "content": system_prompt}
    ]

    print("欢迎使用 AI 聊天助手（支持聊天记录压缩、关键信息提取和 AnythingLLM 集成）！")
    print("输入 'exit' 或按 Ctrl+C 退出")
    print("输入 '/search <关键词>' 可以搜索聊天历史")
    print("提到'文档仓库'、'文件仓库'、'仓库'等词汇时，将访问 AnythingLLM 文档仓库")
    print("当聊天超过5轮或上下文超过3k字符时，将自动压缩聊天记录")
    print("每5次聊天将自动提取关键信息保存到本地")
    print("=" * 60)

    turn_count = 0

    while True:
        try:
            user_input = input("\n你: ")

            if user_input.strip().lower() == 'exit':
                print("再见！")
                break

            if user_input.strip().lower().startswith('/search'):
                handle_search_request(user_input, messages)
                continue

            messages.append({"role": "user", "content": user_input})
            turn_count += 1

            if should_extract_key_info(turn_count):
                print("\n[系统] 检测到5次聊天，正在提取关键信息...")
                extract_key_info(messages)

            if should_summarize(messages, max_turns=5, max_length=3000):
                print("\n[系统] 检测到聊天记录过长，正在压缩...")
                messages = summarize_messages(messages, preserved_ratio=0.3)

            print("\nAI: ", end="", flush=True)

            conn, resp = send_to_llm(messages, tools, stream=True)
            full_response, tool_calls = process_stream_response(resp)
            conn.close()

            if tool_calls:
                for tool_call in tool_calls:
                    try:
                        function_name = tool_call["function"]["name"]
                        arguments_str = tool_call["function"]["arguments"]
                        
                        # 检查参数是否为空
                        if not arguments_str or not arguments_str.strip():
                            print(f"\n[警告] 工具调用参数为空，跳过")
                            continue
                            
                        arguments = json.loads(arguments_str)
                    except json.JSONDecodeError as e:
                        print(f"\n[错误] 工具调用参数解析失败: {e}")
                        print(f"[调试] 原始参数: {arguments_str}")
                        continue
                    except Exception as e:
                        print(f"\n[错误] 工具调用处理失败: {e}")
                        continue

                    if function_name == "search_chat_history":
                        print(f"\n[工具调用] {function_name}")
                        result = search_chat_history(arguments.get("query", ""))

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

                        if result["status"] == "success" and result.get("content"):
                            search_content = result["content"]
                            search_context_prompt = f"""以下是聊天历史记录：

{search_content}

请根据以上聊天历史回答用户的问题。"""

                            search_messages = [
                                {"role": "system", "content": "你是一个聊天历史搜索助手，请根据提供的聊天历史回答用户的问题。"},
                                {"role": "user", "content": search_context_prompt}
                            ]

                            conn, resp = send_to_llm(search_messages, [], stream=True)
                            tool_response, _ = process_stream_response(resp)
                            conn.close()

                            print(tool_response)
                            messages.append({"role": "assistant", "content": tool_response})
                        else:
                            print("抱歉，暂无聊天历史记录。")
                            messages.append({"role": "assistant", "content": "抱歉，暂无聊天历史记录。"})
                    else:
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
