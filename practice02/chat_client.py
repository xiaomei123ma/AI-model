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

def run_chat():
    """运行聊天客户端"""
    # 初始化历史记录
    messages = [
        {"role": "system", "content": system_prompt}
    ]
    
    print("欢迎使用 AI 聊天助手！")
    print("输入 'exit' 或按 Ctrl+C 退出")
    print("=" * 50)
    
    while True:
        try:
            # 获取用户输入
            user_input = input("\n你: ")
            
            if user_input.strip().lower() == 'exit':
                print("再见！")
                break
            
            # 添加用户消息到历史记录
            messages.append({"role": "user", "content": user_input})
            
            # 发送请求到 LLM
            print("\nAI: ", end="", flush=True)
            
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
                "stream": True
            }
            
            if parsed.scheme == "https":
                conn = http.client.HTTPSConnection(host)
            else:
                conn = http.client.HTTPConnection(host)
            
            conn.request("POST", endpoint, body=json.dumps(data), headers=headers)
            
            # 处理流式响应
            resp = conn.getresponse()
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
            
            conn.close()
            
            # 处理工具调用
            if tool_calls:
                for tool_call in tool_calls:
                    function_name = tool_call["function"]["name"]
                    arguments = json.loads(tool_call["function"]["arguments"])
                    
                    print(f"\n[工具调用] {function_name}")
                    
                    # 执行工具函数
                    if function_name == "list_files":
                        result = list_files(arguments["directory"])
                    elif function_name == "rename_file":
                        result = rename_file(arguments["directory"], arguments["old_name"], arguments["new_name"])
                    elif function_name == "delete_file":
                        result = delete_file(arguments["directory"], arguments["filename"])
                    elif function_name == "create_file":
                        result = create_file(arguments["directory"], arguments["filename"], arguments["content"])
                    elif function_name == "read_file":
                        result = read_file(arguments["directory"], arguments["filename"])
                    else:
                        result = {"status": "error", "message": f"未知工具: {function_name}"}
                    
                    # 添加工具响应到历史记录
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
                    
                    # 再次调用 LLM 处理工具结果
                    print("\nAI: ", end="", flush=True)
                    
                    data = {
                        "model": MODEL,
                        "messages": messages,
                        "tools": tools,
                        "stream": True
                    }
                    
                    if parsed.scheme == "https":
                        conn = http.client.HTTPSConnection(host)
                    else:
                        conn = http.client.HTTPConnection(host)
                    
                    conn.request("POST", endpoint, body=json.dumps(data), headers=headers)
                    
                    resp = conn.getresponse()
                    tool_response = ""
                    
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
                                        tool_response += content
                        except json.JSONDecodeError:
                            pass
                    
                    conn.close()
                    
                    # 添加 LLM 对工具结果的总结到历史记录
                    messages.append({"role": "assistant", "content": tool_response})
            else:
                # 添加 LLM 响应到历史记录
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
