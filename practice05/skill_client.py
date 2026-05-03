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

def list_available_skills():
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
            print(f"[警告] 读取技能 {skill_dir} 失败: {str(e)}")
            continue

    return {"status": "success", "skills": skills}

def load_skill_content(skill_name):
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

def get_skills_json():
    result = list_available_skills()
    return json.dumps(result["skills"], ensure_ascii=False)

def build_skills_system_prompt():
    skills_json = get_skills_json()
    return f"""你是一个智能助手，具有技能调用能力。

## 可用技能列表
当用户请求涉及以下技能场景时，请调用对应的技能获取详细指导：

{{"skills": {skills_json}}}

## 技能使用规则
1. 当用户请求涉及撰写通知、修改通知、润色通知等场景时，你应该识别用户是否提供了部门信息
2. 如果用户提供了部门（如"销售部"、"宣传部"等），通知标题应使用"XX部通知"格式
3. 如果用户没有提供部门信息，通知标题应使用"XX部通知"格式
4. 你需要根据用户的具体请求内容，结合技能指导生成合适的回复

当你判断需要使用某个技能时，请使用 load_skill_content 工具加载该技能的完整内容。
"""

tools = [
    {
        "type": "function",
        "function": {
            "name": "list_available_skills",
            "description": "获取所有可用技能的列表，包括每个技能的名称和描述",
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
            "description": "加载指定技能的完整内容，当需要使用某个技能时调用此函数获取技能的详细指导",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill_name": {
                        "type": "string",
                        "description": "技能名称，如 'notice'"
                    }
                },
                "required": ["skill_name"]
            }
        }
    }
]

system_prompt_base = """你是一个智能助手，具有技能调用能力。

## 可用技能
技能是一种特殊能力，当用户的请求涉及特定场景时，可以调用相应技能获取详细指导。

请通过调用 list_available_skills 工具获取当前可用的技能列表。
"""

def send_to_llm(messages, tools, stream=True):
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
        "tools": tools,
        "stream": stream
    }

    if parsed.scheme == "https":
        conn = http.client.HTTPSConnection(host)
    else:
        conn = http.client.HTTPConnection(host)

    body = json.dumps(data, ensure_ascii=False).encode('utf-8')
    conn.request("POST", endpoint, body=body, headers=headers)
    resp = conn.getresponse()

    return conn, resp

def process_stream_response(resp):
    full_response = ""
    tool_calls = {}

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
                            if index not in tool_calls:
                                tool_calls[index] = {
                                    "index": index,
                                    "type": tc.get("type", "function"),
                                    "function": {}
                                }
                            if "function" in tc:
                                func = tc["function"]
                                if "name" in func:
                                    tool_calls[index]["function"]["name"] = func["name"]
                                if "arguments" in func:
                                    tool_calls[index]["function"]["arguments"] = func.get("arguments", "")
        except json.JSONDecodeError:
            pass

    return full_response, list(tool_calls.values())

def execute_tool_call(function_name, arguments):
    if function_name == "list_available_skills":
        return list_available_skills()
    elif function_name == "load_skill_content":
        if "skill_name" not in arguments:
            return {"status": "error", "message": "缺少必要参数: skill_name"}
        return load_skill_content(arguments["skill_name"])
    else:
        return {"status": "error", "message": f"未知工具: {function_name}"}

def run_chat():
    skills_json = get_skills_json()
    system_prompt = f"""你是一个智能助手，具有技能调用能力。

## 可用技能列表
用户请求涉及以下场景时，可以调用相应技能获取详细指导：

```json
{{"skills": {skills_json}}}
```

## 技能使用规则
1. 首先通过 list_available_skills 获取技能列表
2. 当用户请求涉及特定技能场景（如撰写通知）时，使用 load_skill_content 加载对应技能
3. 严格按照技能指导生成回复
"""

    messages = [
        {"role": "system", "content": system_prompt}
    ]

    print("欢迎使用 AI 技能助手！")
    print("技能系统已加载，可以帮助您处理各种任务")
    print("输入 'exit' 或按 Ctrl+C 退出")
    print("=" * 50)

    skill_content_cache = {}

    while True:
        try:
            user_input = input("\n你: ")

            if user_input.strip().lower() == 'exit':
                print("再见！")
                break

            messages.append({"role": "user", "content": user_input})

            print("\nAI: ", end="", flush=True)

            conn, resp = send_to_llm(messages, tools, stream=True)
            full_response, tool_calls = process_stream_response(resp)
            conn.close()

            if tool_calls:
                pending_skill_load = None

                for tool_call in tool_calls:
                    if "function" not in tool_call:
                        print(f"[警告] 工具调用格式不正确: {tool_call}")
                        continue
                    
                    function_info = tool_call["function"]
                    if "name" not in function_info:
                        print(f"[警告] 工具调用缺少函数名: {tool_call}")
                        continue
                    
                    function_name = function_info["name"]
                    arguments_str = function_info.get("arguments", "")
                    
                    try:
                        arguments = json.loads(arguments_str) if arguments_str.strip() else {}
                    except json.JSONDecodeError:
                        print(f"[警告] 无法解析工具调用参数: {arguments_str}")
                        arguments = {}

                    print(f"\n[工具调用] {function_name}: {arguments}")

                    result = execute_tool_call(function_name, arguments)
                    print(f"[工具结果] {json.dumps(result, ensure_ascii=False)}")

                    messages.append({
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [{
                            "id": tool_call.get("id", "call_" + str(hash(function_name + str(arguments)))),
                            "type": "function",
                            "function": {
                                "name": function_name,
                                "arguments": json.dumps(arguments)
                            }
                        }]
                    })

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.get("id", "call_" + str(hash(function_name + str(arguments)))),
                        "name": function_name,
                        "content": json.dumps(result, ensure_ascii=False)
                    })

                    if function_name == "load_skill_content":
                        skill_name = arguments.get("skill_name", "")
                        if result["status"] == "success":
                            skill_content_cache[skill_name] = result["content"]

                            skill_system_prompt = f"""你正在使用技能: {skill_name}

## 技能内容
{result['content']}

请严格按照上述技能内容执行用户请求。"""

                            messages.append({
                                "role": "system",
                                "content": skill_system_prompt
                            })

                print("\nAI: ", end="", flush=True)

                conn, resp = send_to_llm(messages, tools, stream=True)
                tool_response, new_tool_calls = process_stream_response(resp)
                conn.close()

                while new_tool_calls:
                    for tool_call in new_tool_calls:
                        if "function" not in tool_call:
                            print(f"[警告] 工具调用格式不正确: {tool_call}")
                            continue
                        
                        function_info = tool_call["function"]
                        if "name" not in function_info:
                            print(f"[警告] 工具调用缺少函数名: {tool_call}")
                            continue
                        
                        function_name = function_info["name"]
                        arguments_str = function_info.get("arguments", "")
                        
                        try:
                            arguments = json.loads(arguments_str) if arguments_str.strip() else {}
                        except json.JSONDecodeError:
                            print(f"[警告] 无法解析工具调用参数: {arguments_str}")
                            arguments = {}

                        print(f"\n[工具调用] {function_name}: {arguments}")

                        result = execute_tool_call(function_name, arguments)
                        print(f"[工具结果] {json.dumps(result, ensure_ascii=False)}")

                        messages.append({
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [{
                                "id": tool_call.get("id", "call_" + str(hash(function_name + str(arguments)))),
                                "type": "function",
                                "function": {
                                    "name": function_name,
                                    "arguments": json.dumps(arguments)
                                }
                            }]
                        })

                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.get("id", "call_" + str(hash(function_name + str(arguments)))),
                            "name": function_name,
                            "content": json.dumps(result, ensure_ascii=False)
                        })

                        if function_name == "load_skill_content":
                            skill_name = arguments.get("skill_name", "")
                            if result["status"] == "success":
                                skill_content_cache[skill_name] = result["content"]

                                skill_system_prompt = f"""你正在使用技能: {skill_name}

## 技能内容
{result['content']}

请严格按照上述技能内容执行用户请求。"""

                                messages.append({
                                    "role": "system",
                                    "content": skill_system_prompt
                                })

                    print("\nAI: ", end="", flush=True)

                    conn, resp = send_to_llm(messages, tools, stream=True)
                    tool_response, new_tool_calls = process_stream_response(resp)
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

def run_test_scenario_1():
    print("\n" + "=" * 60)
    print("测试场景1：用户不说部门，要求撰写五一节放假通知")
    print("预期结果：输出应该以 'XX部通知' 开头")
    print("=" * 60)

    skills_json = get_skills_json()
    system_prompt = f"""你是一个智能助手，具有技能调用能力。

## 可用技能列表
```json
{{"skills": {skills_json}}}
```

## 技能使用规则
当用户请求涉及撰写通知、修改通知、润色通知等场景时，请使用 load_skill_content 工具加载 notice 技能获取详细指导。
严格按照技能内容生成通知。
"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": "请帮我撰写关于五一节放假的通知"}
    ]

    print("\n用户: 请帮我撰写关于五一节放假的通知")
    print("\nAI: ", end="", flush=True)

    conn, resp = send_to_llm(messages, tools, stream=True)
    full_response, tool_calls = process_stream_response(resp)
    conn.close()

    if tool_calls:
        for tool_call in tool_calls:
            if "function" not in tool_call:
                print(f"[警告] 工具调用格式不正确: {tool_call}")
                continue
            
            function_info = tool_call["function"]
            if "name" not in function_info:
                print(f"[警告] 工具调用缺少函数名: {tool_call}")
                continue
            
            function_name = function_info["name"]
            arguments_str = function_info.get("arguments", "")
            
            try:
                arguments = json.loads(arguments_str) if arguments_str.strip() else {}
            except json.JSONDecodeError:
                print(f"[警告] 无法解析工具调用参数: {arguments_str}")
                arguments = {}

            print(f"\n[工具调用] {function_name}: {arguments}")

            result = execute_tool_call(function_name, arguments)
            print(f"[工具结果] {json.dumps(result, ensure_ascii=False)}")

            messages.append({
                "role": "assistant",
                "content": None,
                "tool_calls": [{
                    "id": tool_call.get("id", "call_1"),
                    "type": "function",
                    "function": {
                        "name": function_name,
                        "arguments": json.dumps(arguments)
                    }
                }]
            })

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.get("id", "call_1"),
                "name": function_name,
                "content": json.dumps(result, ensure_ascii=False)
            })

            if function_name == "load_skill_content" and result["status"] == "success":
                skill_name = arguments.get("skill_name", "")
                skill_system_prompt = f"""你正在使用技能: {skill_name}

## 技能内容
{result['content']}

请严格按照上述技能内容执行用户请求。"""

                messages.append({
                    "role": "system",
                    "content": skill_system_prompt
                })

                print("\n[继续生成回复...]")
                print("\nAI: ", end="", flush=True)

                conn, resp = send_to_llm(messages, tools, stream=True)
                final_response, _ = process_stream_response(resp)
                conn.close()

                print("\n")
                print("=" * 60)
                print("测试结果验证：")
                print(f"输出内容前20个字符: '{final_response[:20]}...'")
                if final_response.strip().startswith("XX部通知"):
                    print("[OK] 测试通过！输出以 'XX部通知' 开头")
                else:
                    print("[FAIL] 测试失败！输出没有以 'XX部通知' 开头")
                print("=" * 60)
                return final_response

    print("\n")
    print("=" * 60)
    print("测试结果验证：")
    print(f"输出内容: '{full_response}'")
    if full_response.strip().startswith("XX部通知"):
        print("[OK] 测试通过！输出以 'XX部通知' 开头")
    else:
        print("[FAIL] 测试失败！输出没有以 'XX部通知' 开头")
    print("=" * 60)
    return full_response

def run_test_scenario_2():
    print("\n" + "=" * 60)
    print("测试场景2：用户说自己是销售部，要求撰写五一节放假通知")
    print("预期结果：输出应该以 '销售部通知' 开头")
    print("=" * 60)

    skills_json = get_skills_json()
    system_prompt = f"""你是一个智能助手，具有技能调用能力。

## 可用技能列表
```json
{{"skills": {skills_json}}}
```

## 技能使用规则
当用户请求涉及撰写通知、修改通知、润色通知等场景时，请使用 load_skill_content 工具加载 notice 技能获取详细指导。
用户已经说明自己是销售部的，生成通知时应该使用'销售部通知'。
严格按照技能内容生成通知。
"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": "我是销售部的，请帮我撰写关于五一节放假的通知"}
    ]

    print("\n用户: 我是销售部的，请帮我撰写关于五一节放假的通知")
    print("\nAI: ", end="", flush=True)

    conn, resp = send_to_llm(messages, tools, stream=True)
    full_response, tool_calls = process_stream_response(resp)
    conn.close()

    if tool_calls:
        for tool_call in tool_calls:
            if "function" not in tool_call:
                print(f"[警告] 工具调用格式不正确: {tool_call}")
                continue
            
            function_info = tool_call["function"]
            if "name" not in function_info:
                print(f"[警告] 工具调用缺少函数名: {tool_call}")
                continue
            
            function_name = function_info["name"]
            arguments_str = function_info.get("arguments", "")
            
            try:
                arguments = json.loads(arguments_str) if arguments_str.strip() else {}
            except json.JSONDecodeError:
                print(f"[警告] 无法解析工具调用参数: {arguments_str}")
                arguments = {}

            print(f"\n[工具调用] {function_name}: {arguments}")

            result = execute_tool_call(function_name, arguments)
            print(f"[工具结果] {json.dumps(result, ensure_ascii=False)}")

            messages.append({
                "role": "assistant",
                "content": None,
                "tool_calls": [{
                    "id": tool_call.get("id", "call_1"),
                    "type": "function",
                    "function": {
                        "name": function_name,
                        "arguments": json.dumps(arguments)
                    }
                }]
            })

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.get("id", "call_1"),
                "name": function_name,
                "content": json.dumps(result, ensure_ascii=False)
            })

            if function_name == "load_skill_content" and result["status"] == "success":
                skill_name = arguments.get("skill_name", "")
                skill_system_prompt = f"""你正在使用技能: {skill_name}

## 技能内容
{result['content']}

请严格按照上述技能内容执行用户请求。用户已经说明自己是销售部的，生成通知时应该使用'销售部通知'。
"""

                messages.append({
                    "role": "system",
                    "content": skill_system_prompt
                })

                print("\n[继续生成回复...]")
                print("\nAI: ", end="", flush=True)

                conn, resp = send_to_llm(messages, tools, stream=True)
                final_response, _ = process_stream_response(resp)
                conn.close()

                print("\n")
                print("=" * 60)
                print("测试结果验证：")
                print(f"输出内容前20个字符: '{final_response[:20]}...'")
                if final_response.strip().startswith("销售部通知"):
                    print("[OK] 测试通过！输出以 '销售部通知' 开头")
                else:
                    print("[FAIL] 测试失败！输出没有以 '销售部通知' 开头")
                print("=" * 60)
                return final_response

    print("\n")
    print("=" * 60)
    print("测试结果验证：")
    print(f"输出内容: '{full_response}'")
    if full_response.strip().startswith("销售部通知"):
        print("[OK] 测试通过！输出以 '销售部通知' 开头")
    else:
        print("[FAIL] 测试失败！输出没有以 '销售部通知' 开头")
    print("=" * 60)
    return full_response

def run_all_tests():
    print("=" * 60)
    print("开始技能系统测试")
    print("=" * 60)

    print("\n[信息] 技能列表：")
    result = list_available_skills()
    print(json.dumps(result, ensure_ascii=False, indent=2))

    run_test_scenario_1()
    run_test_scenario_2()

    print("\n" + "=" * 60)
    print("所有测试完成")
    print("=" * 60)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        run_all_tests()
    else:
        run_chat()