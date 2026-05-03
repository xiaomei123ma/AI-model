# AI 模型实践项目

## 项目介绍

本项目包含三个实践模块，用于学习和测试 AI 模型的使用：

### practice01
- 基础的 LLM 调用示例
- 支持发送简单的聊天请求
- 显示响应结果和统计信息

### practice02
- 高级终端聊天客户端
- 支持流式输出
- 支持历史聊天记录
- 支持工具调用功能

### practice03
- 聊天记录压缩功能
- 关键信息提取和聊天历史搜索功能

### practice04
- 集成 AnythingLLM 文档仓库功能
- 支持通过 API 访问 AnythingLLM 数据
- 自动触发文档仓库查询

### practice05
- 技能系统（Skills System）
- 支持动态加载技能列表
- 支持技能内容加载和执行
- 基于 `.agents/skills` 目录管理技能

### practice06
- 链式工具调用（Chained Tool Calls）
- 支持前一个工具的输出作为后一个工具的输入
- 自动决策下一步操作
- 防止无限循环机制

## 环境配置

1. 复制 `env.env.example` 文件为 `env.env`
2. 配置以下环境变量：
   - `BASE_URL`：API 服务器地址（例如：http://127.0.0.1:1233/v1）
   - `API_KEY`：API 密钥
   - `MODEL`：模型名称

## 安装依赖

```bash
# 安装 python-dotenv 包
python -m pip install python-dotenv
```

## 使用方法

### practice01

```bash
python practice01/llm_test.py
```

### practice02

```bash
python practice02/chat_client.py
```

在终端中输入消息，AI 会实时响应。输入 `exit` 或按 Ctrl+C 退出。

### practice03

#### chat_with_summary.py - 聊天记录压缩版本

```bash
python practice03/chat_with_summary.py
```

功能：
- 支持终端界面输入聊天内容
- 支持流式输出
- 支持历史聊天记录自动添加到上下文
- **自动压缩**：当聊天超过5轮或上下文超过3k字符时，自动压缩聊天记录（前70%压缩，最后30%保留原文）
- 支持 Ctrl+C 或输入 "exit" 退出

#### chat_with_memory.py - 关键信息提取版本

```bash
python practice03/chat_with_memory.py
```

功能：
- 支持终端界面输入聊天内容
- 支持流式输出
- 支持历史聊天记录自动添加到上下文
- **自动压缩**：当聊天超过5轮或上下文超过3k字符时，自动压缩聊天记录
- **关键信息提取**：每5次聊天自动提取关键信息（5W规则：谁Who、做了什么What、什么时候When、在何处Where、为什么Why）
- **聊天历史搜索**：使用 `/search <关键词>` 搜索聊天历史
- 支持 Ctrl+C 或输入 "exit" 退出

聊天历史记录保存在：`D:\chat-log\log.txt`（自动新建目录和文件）

### practice04

#### chat_with_memory.py - AnythingLLM 集成版本

```bash
python practice04/chat_with_memory.py
```

功能：
- 支持终端界面输入聊天内容
- 支持流式输出
- 支持历史聊天记录自动添加到上下文
- **自动压缩**：当聊天超过5轮或上下文超过3k字符时，自动压缩聊天记录
- **关键信息提取**：每5次聊天自动提取关键信息（5W规则）
- **聊天历史搜索**：使用 `/search <关键词>` 搜索聊天历史
- **AnythingLLM 集成**：当提到"文档仓库"、"文件仓库"、"仓库"等词汇时，自动访问 AnythingLLM 文档仓库
- 支持 Ctrl+C 或输入 "exit" 退出

## 工具调用功能

practice02、practice03 和 practice04 支持以下工具调用：

1. **list_files(directory)**：列出目录下的文件及其属性
2. **rename_file(directory, old_name, new_name)**：修改文件名称
3. **delete_file(directory, filename)**：删除文件
4. **create_file(directory, filename, content)**：创建文件并写入内容
5. **read_file(directory, filename)**：读取文件内容

practice03 额外支持：

6. **search_chat_history(query)**：搜索聊天历史记录

practice04 额外支持：

7. **anythingllm_query(message)**：访问 AnythingLLM 文档仓库

### practice05

#### skill_client.py - 技能系统版本

```bash
python practice05/skill_client.py
```

功能：
- 支持终端界面输入聊天内容
- 支持流式输出
- **动态技能列表**：每次对话自动读取 `.agents/skills` 目录下所有技能的名称和描述
- **技能加载**：当需要使用某个技能时，自动加载该技能的完整内容
- 支持 Ctrl+C 或输入 "exit" 退出

#### 技能系统架构

技能存储在 `.agents/skills` 目录下，每个技能是一个单独的文件夹，包含 `SKILL.md` 文件：

```
.agents/
  skills/
    notice/           # 通知撰写技能
      SKILL.md
    another_skill/    # 其他技能
      SKILL.md
```

`SKILL.md` 文件使用 YAML front matter 格式：

```markdown
---
name: skill_name
description: 技能的简要描述
---

# 技能标题

技能的具体内容和使用规则...
```

#### 技能列表获取函数

**list_available_skills()** - 读取 `.agents/skills` 目录下所有技能的元信息

返回格式：
```json
{
  "skills": [
    {"name": "notice", "description": "用于撰写通知、修改通知、润色通知等场景。"}
  ]
}
```

#### 技能内容加载函数

**load_skill_content(skill_name)** - 加载指定技能的完整内容

返回格式：
```json
{
  "status": "success",
  "content": "技能正文内容（YAML front matter 之后的部分）",
  "skill_name": "notice"
}
```

#### 内置测试模式

```bash
python practice05/skill_client.py --test
```

自动运行两个测试场景：
1. 用户不说部门，要求撰写五一节放假通知（预期：以"XX部通知"开头）
2. 用户说是销售部，要求撰写五一节放假通知（预期：以"销售部通知"开头）

### practice06

#### chained_client.py - 链式工具调用版本

```bash
python practice06/chained_client.py
```

功能：
- 支持终端界面输入聊天内容
- **链式工具调用**：前一个工具的输出可以作为后一个工具的输入
- **自动决策**：根据中间结果自动决定下一步操作
- **防止无限循环**：设置最大迭代次数限制（默认10次）
- 支持 Ctrl+C 或输入 "exit" 退出

#### 链式调用上下文管理器

**ChainedCallContext** 类用于在多个工具调用之间传递数据和状态：

```python
class ChainedCallContext:
    def __init__(self, max_iterations=10):
        self.max_iterations = max_iterations  # 最大迭代次数
        self.current_iteration = 0            # 当前迭代次数
        self.history = []                     # 已执行步骤历史
        self.variables = {}                   # 中间变量存储
        self.final_answer = None              # 最终答案
        self.is_completed = False             # 任务是否完成
```

#### 链式调用执行函数

**execute_chained_tool_call(user_request, max_iterations=10)** - 实现链式工具调用的完整流程：

1. 初始化消息历史，包含 system prompt
2. 循环最多 `max_iterations` 次：
   - 构建分析提示词（包含用户请求和已执行步骤历史）
   - 调用 LLM 决定下一步操作
   - 解析 LLM 响应（支持 JSON 格式和 tool_calls 格式）
   - 如果任务完成，返回最终回答
   - 如果需继续调用，执行工具并记录到上下文
   - 将结果添加到消息历史，继续下一轮

#### 分析提示词构建函数

**build_analysis_prompt(user_request, context)** - 构建包含以下内容的提示词：

- 用户原始请求
- 已执行的工具调用历史（工具名、参数、结果）
- 决策规则说明
- JSON 输出格式要求

#### 输出格式要求

LLM 需要按照以下 JSON 格式返回决策：

**完成任务时：**
```json
{"done": true, "answer": "最终回答内容"}
```

**继续调用工具时：**
```json
{"done": false, "tool_call": {"name": "工具名称", "arguments": {"参数名": "参数值"}}}
```

#### 新增工具列表

practice06 扩展了以下工具：

8. **search_files(directory, keyword)**：搜索目录下包含指定关键词的文件
9. **fetch_webpage(url)**：获取指定URL的网页内容

#### 内置测试模式

```bash
python practice06/chained_client.py --test
```

自动运行三个测试场景：

1. **文件搜索链式调用**：
   - 用户请求："请查找 practice06 目录下所有包含'def'关键词的文件，并总结这些文件的主要内容"
   - 预期流程：搜索文件 → 读取文件内容 → 总结内容

2. **多文件操作**：
   - 用户请求："读取1.txt和2.txt两个文件，文件内容都是正整数，把两个数相加的和写入result.txt文件"
   - 预期流程：读取文件1 → 读取文件2 → 计算求和 → 创建结果文件

3. **网页处理链式调用**：
   - 用户请求："访问网页并总结内容，保存到practice07/summary.txt"
   - 预期流程：获取网页内容 → 总结内容 → 创建文件

#### 链式调用示例

场景：查找并读取文件
```
用户: 查找当前目录下所有包含"def"的文件，然后读取第一个文件的内容

链式调用流程：
[第1轮] 调用 search_files(directory=".", keyword="def")
        → 结果：找到文件列表 ["file1.py", "file2.py"]
        
[第2轮] 根据结果调用 read_file(directory=".", filename="file1.py")
        → 结果：文件内容
        
[第3轮] 判断任务完成，返回总结
```

示例用法：
- "列出当前目录下的文件"
- "在 practice02 目录创建一个名为 test.txt 的文件，内容为 'Hello World'"
- "读取 practice02 目录下的 test.txt 文件"
- "删除 practice02 目录下的 test.txt 文件"
- "将 practice02 目录下的 test.txt 重命名为 example.txt"
- "/search 苹果" - 搜索聊天历史中的"苹果"相关内容
- "文档仓库中有关于 Python 的资料吗？" - 访问 AnythingLLM 文档仓库

practice05 技能系统示例：
- "帮我撰写关于五一节放假的通知" - 自动使用 notice 技能撰写通知
- "我是人事部的，帮我润色一下这份通知" - 使用 notice 技能润色通知

## 注意事项

- 确保 API 服务器正在运行
- 确保环境变量配置正确
- 工具调用功能需要模型支持函数调用能力
- practice03 的聊天历史功能需要模型支持工具调用和函数调用能力
