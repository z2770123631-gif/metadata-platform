#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
企业元数据管理平台
基于DeepSeek大语言模型的智能元数据管理系统
"""

import os
import json
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string
from openai import OpenAI
from config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_API_BASE,
    MODEL_NAME,
    HOST,
    PORT,
    LOG_ENABLED,
    LOG_FILE
)
from metadata_module import (
    METADATA_TOOLS,
    execute_metadata_tool
)
from ai_analysis_module import (
    AI_ANALYSIS_TOOLS,
    execute_ai_analysis_tool
)
from connector_module import (
    CONNECTOR_TOOLS,
    execute_connector_tool
)
from visual_module import (
    VISUAL_TOOLS,
    execute_visual_tool
)
from monitor_module import (
    MONITOR_TOOLS,
    execute_monitor_tool
)
from governance_module import (
    GOVERNANCE_TOOLS,
    execute_governance_tool
)
from classification_module import (
    CLASSIFICATION_TOOLS,
    execute_classification_tool
)

# 初始化
client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_API_BASE)
app = Flask(__name__)

# 对话历史
conversation_histories = {}


def get_history(user_id: str):
    if user_id not in conversation_histories:
        conversation_histories[user_id] = []
    return conversation_histories[user_id]


def add_to_history(user_id: str, role: str, content: str):
    history = get_history(user_id)
    history.append({"role": role, "content": content})
    if len(history) > 20:
        conversation_histories[user_id] = history[-20:]


def answer_question(user_id: str, question: str) -> str:
    """回答问题（支持工具调用）"""
    try:
        add_to_history(user_id, "user", question)
        
        system_prompt = """你是一个企业元数据管理助手。你的任务是帮助企业管理和理解数据资产。

你的能力：
1. 元数据管理：查询数据表、字段、标准规范、血缘关系
2. AI分析：数据质量评估、问题发现、治理建议
3. 数据源连接：添加数据源、采集元数据
4. 数据地图：查看数据资产分布、血缘关系图、热力图
5. 变更监控：记录变更、查看告警、监控统计
6. 治理工作流：创建问题、分配任务、自动发现问题
7. 分类分级：数据分类、敏感度评估、保护建议

回答要求：
1. 准确理解用户的数据管理需求
2. 使用工具查询相关信息
3. 提供专业的数据治理建议
4. 回答要简洁、专业、准确

请用中文回答问题。"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            *get_history(user_id)
        ]
        
        # 合并所有工具定义
        all_tools = METADATA_TOOLS + AI_ANALYSIS_TOOLS + CONNECTOR_TOOLS + VISUAL_TOOLS + MONITOR_TOOLS + GOVERNANCE_TOOLS + CLASSIFICATION_TOOLS
        
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            tools=all_tools,
            tool_choice="auto",
            temperature=0.3,
            max_tokens=1500
        )
        
        response_message = response.choices[0].message
        
        if response_message.tool_calls:
            messages.append(response_message)
            
            for tool_call in response_message.tool_calls:
                function_name = tool_call.function.name
                function_args = json.loads(tool_call.function.arguments)
                
                if function_name in [t['function']['name'] for t in AI_ANALYSIS_TOOLS]:
                    tool_result = execute_ai_analysis_tool(function_name, function_args)
                elif function_name in [t['function']['name'] for t in CONNECTOR_TOOLS]:
                    tool_result = execute_connector_tool(function_name, function_args)
                elif function_name in [t['function']['name'] for t in VISUAL_TOOLS]:
                    tool_result = execute_visual_tool(function_name, function_args)
                elif function_name in [t['function']['name'] for t in MONITOR_TOOLS]:
                    tool_result = execute_monitor_tool(function_name, function_args)
                elif function_name in [t['function']['name'] for t in GOVERNANCE_TOOLS]:
                    tool_result = execute_governance_tool(function_name, function_args)
                elif function_name in [t['function']['name'] for t in CLASSIFICATION_TOOLS]:
                    tool_result = execute_classification_tool(function_name, function_args)
                else:
                    tool_result = execute_metadata_tool(function_name, function_args)
                
                messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "content": tool_result
                })
            
            final_response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                temperature=0.3,
                max_tokens=1500
            )
            
            answer = final_response.choices[0].message.content
        else:
            answer = response_message.content
        
        add_to_history(user_id, "assistant", answer)
        return answer
        
    except Exception as e:
        return f"抱歉，回答问题时出现错误: {str(e)}"


# Web界面
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>企业元数据管理平台</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Microsoft YaHei', sans-serif; background: #f0f2f5; }
        .header {
            background: linear-gradient(135deg, #1a5276 0%, #2980b9 100%);
            color: white;
            padding: 20px;
            text-align: center;
        }
        .header h1 { font-size: 24px; }
        .container { max-width: 1000px; margin: 20px auto; padding: 0 20px; }
        .chat-box {
            background: white;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            height: 500px;
            overflow-y: auto;
            padding: 20px;
            margin-bottom: 20px;
        }
        .message { margin-bottom: 15px; }
        .message.user { text-align: right; }
        .message .bubble {
            display: inline-block;
            max-width: 70%;
            padding: 12px 16px;
            border-radius: 18px;
            font-size: 14px;
            line-height: 1.5;
        }
        .message.user .bubble { background: #2980b9; color: white; border-bottom-right-radius: 4px; }
        .message.bot .bubble { background: white; color: #333; border-bottom-left-radius: 4px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        .input-area { display: flex; gap: 10px; }
        .input-area input {
            flex: 1;
            padding: 12px 16px;
            border: 2px solid #ddd;
            border-radius: 25px;
            font-size: 14px;
            outline: none;
        }
        .input-area input:focus { border-color: #2980b9; }
        .input-area button {
            padding: 12px 24px;
            background: #2980b9;
            color: white;
            border: none;
            border-radius: 25px;
            cursor: pointer;
        }
        .quick-actions { margin-bottom: 15px; }
        .quick-btn {
            display: inline-block;
            padding: 8px 16px;
            background: #e8f4fd;
            color: #2980b9;
            border-radius: 20px;
            font-size: 12px;
            margin-right: 10px;
            cursor: pointer;
        }
        .quick-btn:hover { background: #2980b9; color: white; }
    </style>
</head>
<body>
    <div class="header">
        <h1>企业元数据管理平台</h1>
        <p>智能数据资产管理助手</p>
    </div>
    <div class="container">
        <div class="chat-box" id="chatBox"></div>
        <div class="quick-actions">
            <span class="quick-btn" onclick="ask('列出所有数据表')">数据表列表</span>
            <span class="quick-btn" onclick="ask('查看客户表详情')">客户表详情</span>
            <span class="quick-btn" onclick="ask('查看数据标准')">数据标准</span>
            <span class="quick-btn" onclick="ask('查看数据血缘')">数据血缘</span>
            <span class="quick-btn" onclick="ask('分析客户表数据质量')">数据质量</span>
            <span class="quick-btn" onclick="ask('运行完整数据分析')">完整分析</span>
            <span class="quick-btn" onclick="ask('获取数据治理建议')">治理建议</span>
            <span class="quick-btn" onclick="ask('查看质量趋势')">质量趋势</span>
            <span class="quick-btn" onclick="ask('查看数据资产地图')">数据地图</span>
            <span class="quick-btn" onclick="ask('查看数据血缘关系图')">血缘图</span>
            <span class="quick-btn" onclick="ask('查看敏感度热力图')">敏感度</span>
            <span class="quick-btn" onclick="ask('自动发现数据问题')">问题发现</span>
            <span class="quick-btn" onclick="ask('查看变更监控')">变更监控</span>
            <span class="quick-btn" onclick="ask('自动分类所有数据')">分类分级</span>
        </div>
        <div class="input-area">
            <input type="text" id="questionInput" placeholder="请输入问题..." onkeypress="if(event.key==='Enter')ask()">
            <button onclick="ask()">发送</button>
        </div>
    </div>
    <script>
        function addMessage(content, isUser) {
            const chatBox = document.getElementById('chatBox');
            const div = document.createElement('div');
            div.className = 'message ' + (isUser ? 'user' : 'bot');
            div.innerHTML = '<div class="bubble">' + content.replace(/\\n/g, '<br>') + '</div>';
            chatBox.appendChild(div);
            chatBox.scrollTop = chatBox.scrollHeight;
        }
        async function ask(question) {
            const input = document.getElementById('questionInput');
            const q = question || input.value.trim();
            if (!q) return;
            addMessage(q, true);
            input.value = '';
            try {
                const response = await fetch('/api/ask', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({question: q, user_id: 'web_user'})
                });
                const data = await response.json();
                addMessage(data.answer, false);
            } catch (error) {
                addMessage('错误: ' + error.message, false);
            }
        }
    </script>
</body>
</html>
"""


@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route('/api/ask', methods=['POST'])
def api_ask():
    data = request.json
    question = data.get('question', '')
    user_id = data.get('user_id', 'default')
    answer = answer_question(user_id, question)
    return jsonify({'answer': answer})


@app.route('/api/tables')
def api_tables():
    from metadata_module import get_all_tables
    return jsonify(get_all_tables())


@app.route('/api/standards')
def api_standards():
    from metadata_module import get_data_standards
    return jsonify(get_data_standards())


@app.route('/api/lineage')
def api_lineage():
    from metadata_module import get_all_lineage
    return jsonify(get_all_lineage())


def main():
    print("""
╔══════════════════════════════════════════════════════════════╗
║              企业元数据管理平台                               ║
║                 (基于DeepSeek大语言模型)                      ║
║                                                              ║
║  功能说明:                                                   ║
║     1. 元数据字典管理（数据表、字段、描述）                   ║
║     2. 数据标准规范（命名、类型、质量、安全）                 ║
║     3. 数据血缘分析（上下游关系追踪）                        ║
║     4. 数据质量评估（完整性、准确性、一致性）                 ║
║     5. AI智能问答（自然语言查询元数据）                       ║
║                                                              ║
║  访问地址: http://localhost:8001                             ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    if DEEPSEEK_API_KEY == "your_api_key_here":
        print("[错误] 请先配置DeepSeek API Key!")
        return
    
    print("[启动] 服务启动中...")
    print(f"[地址] http://localhost:{PORT}")
    print("[退出] 按 Ctrl+C 退出")
    
    app.run(host=HOST, port=PORT, debug=False)


if __name__ == '__main__':
    main()
