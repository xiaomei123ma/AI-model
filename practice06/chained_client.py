import os
import re
import json
import http.client
import sys
import traceback
from urllib.parse import urlparse
from dotenv import load_dotenv

load_dotenv(dotenv_path=r"D:\课程\人工智能提示\AI MODEL\env.env")

BASE_URL = os.getenv("BASE_URL")
API_KEY = os.getenv("API_KEY")
MODEL = os.getenv("MODEL")
SKILLS_DIR = r"D:\课程\人工智能提示\AI MODEL\.agents\skills"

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
                    "mtime": stat.st_size
                })
        return {"status": "success", "files": files}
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

def search_files(directory, keyword):
    """搜索目录下包含指定关键词的文件"""
    try:
        results = []
        for filename in os.listdir(directory):
            filepath = os.path.join(directory, filename)
            if os.path.isfile(filepath):
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if keyword in content:
                            results.append({
                                "filename": filename,
                                "path": filepath,
                                "match_count": content.count(keyword)
                            })
                except:
                    continue
        return {"status": "success", "results": results}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def fetch_webpage(url):
    """获取网页内容"""
    try:
        parsed = urlparse(url)
        host = parsed.netloc
        path = parsed.path or '/'
        if parsed.query:
            path += '?' + parsed.query

        if parsed.scheme == "https":
            conn = http.client.HTTPSConnection(host)
        else:
            conn = http.client.HTTPConnection(host)

        conn.request("GET", path)
        resp = conn.getresponse()
        content = resp.read().decode('utf-8')
        conn.close()

        return {"status": "success", "content": content, "url": url}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def list_available_skills():
    """读取 .agents/skills 目录下所有技能"""
    skills = []
    if not os.path.exists(SKILLS_DIR):
        return {"status": "success", "skills": skills}

    for skill_dir in os.listdir(SKILLS_DIR):
        skill_path = os.path.join(SKILLS_DIR, skill_dir)
        if not os.path.isdir(skill_path):
            continue

        skill_md_path = os.path.join(skill_path, "SKILL.md")
        if not os.path.exists(skill_md_path):
            continue

        try:
            with open(skill_md_path, 'r', encoding='utf-8') as f:
                content = f.read()

            front_matter_match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
            if front_matter_match:
                front_matter = front_matter_match.group(1)
                name_match = re.search(r'^name:\s*["\']?(.+?)["\']?\s*$', front_matter, re.MULTILINE)
                desc_match = re.search(r'^description:\s*["\']?(.+?)["\']?\s*$', front_matter, re.MULTILINE)

                name = name_match.group(1).strip() if name_match else skill_dir
                description = desc_match.group(1).strip() if desc_match else ""

                skills.append({
                    "name": name,
                    "description": description
                })
        except Exception as e:
            continue

    return {"status": "success", "skills": skills}

def load_skill_content(skill_name):
    """加载指定技能的内容"""
    skill_path = os.path.join(SKILLS_DIR, skill_name, "SKILL.md")

    if not os.path.exists(skill_path):
        return {"status": "error", "message": f"技能 {skill_name} 不存在"}

    try:
        with open(skill_path, 'r', encoding='utf-8') as f:
            content = f.read()

        front_matter_match = re.match(r'^---\n.*?\n---\s*\n*', content, re.DOTALL)
        if front_matter_match:
            body_content = content[front_matter_match.end():].strip()
        else:
            body_content = content

        return {"status": "success", "content": body_content, "skill_name": skill_name}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# 工具定义
tools = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "列出目录下的文件及其属性",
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
            "name": "read_file",
            "description": "读取指定文件的内容",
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
            "name": "search_files",
            "description": "搜索目录下包含指定关键词的所有文件",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "要搜索的目录路径"
                    },
                    "keyword": {
                        "type": "string",
                        "description": "要搜索的关键词"
                    }
                },
                "required": ["directory", "keyword"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_webpage",
            "description": "获取指定URL的网页内容",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "要访问的网页URL"
                    }
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_available_skills",
            "description": "获取所有可用技能的列表",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "load_skill_content",
            "description": "加载指定技能的完整内容",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill_name": {
                        "type": "string",
                        "description": "技能名称"
                    }
                },
                "required": ["skill_name"]
            }
        }
    }
]

class ChainedCallContext:
    """链式调用上下文管理器，用于在多个工具调用之间传递数据和状态"""
    
    def __init__(self, max_iterations=10):
        self.max_iterations = max_iterations
        self.current_iteration = 0
        self.history = []
        self.variables = {}
        self.final_answer = None
        self.is_completed = False
    
    def add_step(self, tool_name, arguments, result):
        """记录一步工具调用"""
        self.history.append({
            "iteration": self.current_iteration,
            "tool_name": tool_name,
            "arguments": arguments,
            "result": result
        })
    
    def set_variable(self, name, value):
        """设置中间变量"""
        self.variables[name] = value
    
    def get_variable(self, name, default=None):
        """获取中间变量"""
        return self.variables.get(name, default)
    
    def increment_iteration(self):
        """增加迭代次数"""
        self.current_iteration += 1
    
    def should_continue(self):
        """判断是否应该继续迭代"""
        return not self.is_completed and self.current_iteration < self.max_iterations
    
    def complete(self, answer):
        """标记任务完成"""
        self.is_completed = True
        self.final_answer = answer
    
    def get_history_summary(self):
        """获取历史记录摘要"""
        summary = []
        for step in self.history:
            summary.append({
                "工具": step["tool_name"],
                "参数": step["arguments"],
                "结果状态": step["result"].get("status", "unknown")
            })
        return summary

def send_to_llm(messages, tools=None, stream=False):
    """发送请求到 LLM"""
    parsed = urlparse(BASE_URL)
    host = parsed.netloc
    endpoint = "/v1/chat/completions"

    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Authorization": f"Bearer {API_KEY}"
    }

    data = {
        "model": MODEL,
        "messages": messages,
        "stream": stream
    }
    
    if tools:
        data["tools"] = tools

    if parsed.scheme == "https":
        conn = http.client.HTTPSConnection(host)
    else:
        conn = http.client.HTTPConnection(host)

    body = json.dumps(data, ensure_ascii=False).encode('utf-8')
    conn.request("POST", endpoint, body=body, headers=headers)
    resp = conn.getresponse()

    return conn, resp

def parse_llm_response(response_text):
    """解析 LLM 响应，提取 JSON 内容"""
    try:
        response_text = response_text.strip()
        
        if response_text.startswith("```json"):
            response_text = response_text[7:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
        
        response_text = response_text.strip()
        
        return json.loads(response_text)
    except json.JSONDecodeError as e:
        print(f"JSON 解析失败: {e}")
        return None
    except Exception as e:
        print(f"响应解析异常: {e}")
        return None

def execute_tool_call(function_name, arguments):
    """执行工具调用"""
    try:
        if function_name == "list_files":
            return list_files(arguments.get("directory", ""))
        elif function_name == "read_file":
            return read_file(arguments.get("directory", ""), arguments.get("filename", ""))
        elif function_name == "create_file":
            return create_file(arguments.get("directory", ""), arguments.get("filename", ""), arguments.get("content", ""))
        elif function_name == "search_files":
            return search_files(arguments.get("directory", ""), arguments.get("keyword", ""))
        elif function_name == "fetch_webpage":
            return fetch_webpage(arguments.get("url", ""))
        elif function_name == "list_available_skills":
            return list_available_skills()
        elif function_name == "load_skill_content":
            return load_skill_content(arguments.get("skill_name", ""))
        else:
            return {"status": "error", "message": f"未知工具: {function_name}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def build_analysis_prompt(user_request, context):
    """构建分析提示词"""
    history_summary = json.dumps(context.get_history_summary(), ensure_ascii=False, indent=2)
    
    prompt = f"""你是一个智能助手，具有链式工具调用能力。请根据用户请求和已执行的步骤，决定下一步操作。

## 用户原始请求
{user_request}

## 已执行的步骤历史
{history_summary}

## 中间变量
{json.dumps(context.variables, ensure_ascii=False)}

## 决策规则
1. 分析用户请求和已执行步骤，判断任务是否已完成
2. 如果任务已完成，输出最终回答
3. 如果需要继续执行，选择合适的工具并调用
4. 可以使用前一步工具的输出作为下一步工具的输入参数
5. 注意检查工具执行结果，根据结果调整后续操作

## 可用工具列表
- list_files(directory): 列出目录下的文件
- read_file(directory, filename): 读取文件内容
- create_file(directory, filename, content): 创建文件
- search_files(directory, keyword): 搜索包含关键词的文件
- fetch_webpage(url): 获取网页内容
- list_available_skills(): 获取技能列表
- load_skill_content(skill_name): 加载技能内容

## 输出格式要求
请严格按照以下 JSON 格式输出：

### 完成任务时：
```json
{{"done": true, "answer": "最终回答内容"}}
```

### 继续调用工具时：
```json
{{"done": false, "tool_call": {{"name": "工具名称", "arguments": {{"参数名": "参数值"}}}}}}
```

请确保输出是有效的 JSON 格式，不要包含其他内容。
"""
    
    return prompt

def execute_chained_tool_call(user_request, max_iterations=10):
    """执行链式工具调用的完整流程"""
    context = ChainedCallContext(max_iterations=max_iterations)
    
    system_prompt = """你是一个智能助手，具有链式工具调用能力。

## 链式调用规则
1. 你可以进行多步工具调用，前一个工具的输出可以作为后一个工具的输入
2. 每次调用工具后，会根据结果决定下一步操作
3. 当任务完成时，输出最终回答

## 工具调用示例
场景：查找文件并读取内容
1. 第一步：调用 list_files 获取目录列表
2. 第二步：根据结果调用 read_file 读取特定文件
3. 第三步：总结内容并完成任务

## 输出格式
你必须按照 JSON 格式输出决策结果，格式如下：
- 完成任务：{"done": true, "answer": "最终回答"}
- 继续调用：{"done": false, "tool_call": {"name": "工具名", "arguments": {...}}}
"""
    
    messages = [
        {"role": "system", "content": system_prompt}
    ]

    while context.should_continue():
        print(f"\n[链式调用] 第 {context.current_iteration + 1} 轮")
        
        analysis_prompt = build_analysis_prompt(user_request, context)
        messages.append({"role": "user", "content": analysis_prompt})
        
        conn, resp = send_to_llm(messages, tools, stream=False)
        response_data = resp.read().decode('utf-8')
        conn.close()

        try:
            parsed = json.loads(response_data)
            if "choices" in parsed and len(parsed["choices"]) > 0:
                choice = parsed["choices"][0]["message"]
                
                if "tool_calls" in choice and choice["tool_calls"]:
                    tool_call = choice["tool_calls"][0]["function"]
                    tool_name = tool_call["name"]
                    arguments = json.loads(tool_call["arguments"])
                elif "content" in choice and choice["content"]:
                    parsed_content = parse_llm_response(choice["content"])
                    if parsed_content:
                        if parsed_content.get("done"):
                            context.complete(parsed_content.get("answer", "任务已完成"))
                            break
                        elif "tool_call" in parsed_content:
                            tool_name = parsed_content["tool_call"]["name"]
                            arguments = parsed_content["tool_call"]["arguments"]
                        else:
                            context.complete(choice["content"])
                            break
                    else:
                        context.complete(choice["content"])
                        break
                else:
                    context.complete("无法解析响应")
                    break
            else:
                context.complete("未收到有效响应")
                break
        except Exception as e:
            print(f"解析响应失败: {e}")
            context.complete(f"解析响应失败: {str(e)}")
            break
        
        print(f"[工具调用] {tool_name}({json.dumps(arguments, ensure_ascii=False)})")
        
        result = execute_tool_call(tool_name, arguments)
        print(f"[工具结果] {json.dumps(result, ensure_ascii=False)}")
        
        context.add_step(tool_name, arguments, result)
        context.increment_iteration()
        
        if result.get("status") == "success":
            if "content" in result:
                context.set_variable("last_content", result["content"])
            if "results" in result:
                context.set_variable("last_results", result["results"])
            if "files" in result:
                context.set_variable("last_files", result["files"])

    if context.final_answer:
        print(f"\n[最终结果] {context.final_answer}")
    else:
        context.complete("达到最大迭代次数，任务未完成")
    
    return context.final_answer or "任务未完成"

def run_test_scenario_1():
    """测试场景1：文件搜索链式调用"""
    print("\n" + "=" * 60)
    print("测试场景1：文件搜索链式调用")
    print("用户请求：查找 practice06 目录下所有包含'def'关键词的文件，并总结这些文件的主要内容")
    print("=" * 60)
    
    user_request = "请查找 practice06 目录下所有包含'def'关键词的文件，并总结这些文件的主要内容"
    result = execute_chained_tool_call(user_request, max_iterations=5)
    
    print("\n" + "=" * 60)
    print("测试结果：")
    print(result)
    print("=" * 60)
    return result

def run_test_scenario_2():
    """测试场景2：多文件操作"""
    print("\n" + "=" * 60)
    print("测试场景2：多文件操作")
    print("用户请求：读取1.txt和2.txt两个文件，把两个数相加的和写入result.txt")
    print("=" * 60)
    
    os.makedirs(r"D:\课程\人工智能提示\AI MODEL\practice06", exist_ok=True)
    
    with open(r"D:\课程\人工智能提示\AI MODEL\practice06\1.txt", 'w') as f:
        f.write("100")
    with open(r"D:\课程\人工智能提示\AI MODEL\practice06\2.txt", 'w') as f:
        f.write("200")
    
    user_request = "读取 D:\\课程\\人工智能提示\\AI MODEL\\practice06\\1.txt 和 D:\\课程\\人工智能提示\\AI MODEL\\practice06\\2.txt 两个文件，文件内容都是正整数，把两个数相加的和写入 result.txt 文件。"
    result = execute_chained_tool_call(user_request, max_iterations=5)
    
    print("\n" + "=" * 60)
    print("测试结果：")
    print(result)
    
    result_path = r"D:\课程\人工智能提示\AI MODEL\practice06\result.txt"
    if os.path.exists(result_path):
        with open(result_path, 'r') as f:
            content = f.read()
        print(f"result.txt 内容: {content}")
        if content.strip() == "300":
            print("✓ 测试通过！计算正确")
        else:
            print("✗ 测试失败！计算结果不正确")
    else:
        print("✗ 测试失败！result.txt 未创建")
    print("=" * 60)
    return result

def run_test_scenario_3():
    """测试场景3：网页处理链式调用"""
    print("\n" + "=" * 60)
    print("测试场景3：网页处理链式调用")
    print("用户请求：访问网页并总结内容，保存到practice07/summary.txt")
    print("=" * 60)
    
    user_request = "访问 https://www.nsu.edu.cn/HTML/news/2024/06/article_3974.html 并总结页面内容，保存到 practice07/summary.txt"
    result = execute_chained_tool_call(user_request, max_iterations=5)
    
    print("\n" + "=" * 60)
    print("测试结果：")
    print(result)
    
    result_path = r"D:\课程\人工智能提示\AI MODEL\practice07\summary.txt"
    if os.path.exists(result_path):
        print("✓ 测试通过！summary.txt 已创建")
    else:
        print("✗ 测试失败！summary.txt 未创建")
    print("=" * 60)
    return result

def run_all_tests():
    """运行所有测试"""
    print("=" * 60)
    print("开始链式工具调用测试")
    print("=" * 60)
    
    run_test_scenario_1()
    run_test_scenario_2()
    run_test_scenario_3()
    
    print("\n" + "=" * 60)
    print("所有测试完成")
    print("=" * 60)

def run_chat():
    """运行聊天客户端"""
    print("欢迎使用链式工具调用助手！")
    print("支持多步工具调用，前一个工具的输出可以作为后一个工具的输入")
    print("输入 'exit' 或按 Ctrl+C 退出")
    print("=" * 50)
    
    while True:
        try:
            user_input = input("\n你: ")
            
            if user_input.strip().lower() == 'exit':
                print("再见！")
                break
            
            print("\nAI: 正在分析请求...")
            result = execute_chained_tool_call(user_input, max_iterations=10)
            print(f"\n最终回答: {result}")
            
        except KeyboardInterrupt:
            print("\n再见！")
            break
        except Exception as e:
            print(f"\n错误: {str(e)}")
            traceback.print_exc()
            continue

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        run_all_tests()
    else:
        run_chat()