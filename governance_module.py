#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据治理工作流模块 - 问题发现、通知、整改、验证
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional
from collections import defaultdict

WORKFLOW_DIR = "governance_data"
ISSUES_FILE = os.path.join(WORKFLOW_DIR, "issues.json")
TASKS_FILE = os.path.join(WORKFLOW_DIR, "tasks.json")


def ensure_dir():
    """确保目录存在"""
    os.makedirs(WORKFLOW_DIR, exist_ok=True)


def load_json(filepath: str) -> dict:
    """加载JSON文件"""
    if os.path.exists(filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}


def save_json(filepath: str, data: dict):
    """保存JSON文件"""
    ensure_dir()
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ========== 问题管理 ==========

def create_issue(title: str, description: str, severity: str, table_id: str = None) -> dict:
    """创建数据治理问题"""
    issues = load_json(ISSUES_FILE)
    
    issue_id = f"ISS{len(issues) + 1:06d}"
    
    issue = {
        "id": issue_id,
        "title": title,
        "description": description,
        "severity": severity,
        "table_id": table_id,
        "status": "待处理",
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "assignee": None,
        "resolution": None
    }
    
    issues[issue_id] = issue
    save_json(ISSUES_FILE, issues)
    
    return {"success": True, "issue_id": issue_id, "message": f"问题已创建: {issue_id}"}


def get_issues(status: str = None, severity: str = None) -> List[dict]:
    """获取问题列表"""
    issues = load_json(ISSUES_FILE)
    
    results = []
    for issue in issues.values():
        if status and issue["status"] != status:
            continue
        if severity and issue["severity"] != severity:
            continue
        results.append(issue)
    
    return sorted(results, key=lambda x: x["created_at"], reverse=True)


def assign_issue(issue_id: str, assignee: str) -> dict:
    """分配问题"""
    issues = load_json(ISSUES_FILE)
    
    if issue_id not in issues:
        return {"success": False, "error": f"未找到问题: {issue_id}"}
    
    issues[issue_id]["assignee"] = assignee
    issues[issue_id]["status"] = "处理中"
    issues[issue_id]["updated_at"] = datetime.now().isoformat()
    
    save_json(ISSUES_FILE, issues)
    return {"success": True, "message": f"问题已分配给 {assignee}"}


def resolve_issue(issue_id: str, resolution: str) -> dict:
    """解决问题"""
    issues = load_json(ISSUES_FILE)
    
    if issue_id not in issues:
        return {"success": False, "error": f"未找到问题: {issue_id}"}
    
    issues[issue_id]["status"] = "已解决"
    issues[issue_id]["resolution"] = resolution
    issues[issue_id]["updated_at"] = datetime.now().isoformat()
    
    save_json(ISSUES_FILE, issues)
    return {"success": True, "message": "问题已解决"}


# ========== 治理任务管理 ==========

def create_governance_task(title: str, task_type: str, description: str, due_date: str = None) -> dict:
    """创建治理任务"""
    tasks = load_json(TASKS_FILE)
    
    task_id = f"TASK{len(tasks) + 1:06d}"
    
    task = {
        "id": task_id,
        "title": title,
        "type": task_type,
        "description": description,
        "status": "待开始",
        "priority": "中",
        "due_date": due_date,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "assignee": None,
        "progress": 0
    }
    
    tasks[task_id] = task
    save_json(TASKS_FILE, tasks)
    
    return {"success": True, "task_id": task_id, "message": f"任务已创建: {task_id}"}


def get_tasks(status: str = None) -> List[dict]:
    """获取任务列表"""
    tasks = load_json(TASKS_FILE)
    
    results = []
    for task in tasks.values():
        if status and task["status"] != status:
            continue
        results.append(task)
    
    return sorted(results, key=lambda x: x["created_at"], reverse=True)


def update_task_progress(task_id: str, progress: int) -> dict:
    """更新任务进度"""
    tasks = load_json(TASKS_FILE)
    
    if task_id not in tasks:
        return {"success": False, "error": f"未找到任务: {task_id}"}
    
    tasks[task_id]["progress"] = min(100, max(0, progress))
    tasks[task_id]["updated_at"] = datetime.now().isoformat()
    
    if progress >= 100:
        tasks[task_id]["status"] = "已完成"
    
    save_json(TASKS_FILE, tasks)
    return {"success": True, "message": f"任务进度已更新: {progress}%"}


# ========== 自动问题发现 ==========

def auto_discover_issues() -> List[dict]:
    """自动发现数据治理问题"""
    from metadata_module import METADATA_DICT
    
    discovered_issues = []
    
    for table_id, table in METADATA_DICT.items():
        columns = table.get("columns", [])
        
        # 检查缺少主键
        pk_columns = [c for c in columns if c.get("is_pk")]
        if not pk_columns:
            issue = {
                "title": f"表 {table['name']} 缺少主键",
                "description": f"表 {table['name']} 没有定义主键，建议添加主键字段",
                "severity": "high",
                "table_id": table_id
            }
            discovered_issues.append(issue)
        
        # 检查缺少描述
        columns_without_desc = [c for c in columns if not c.get("description")]
        if columns_without_desc:
            issue = {
                "title": f"表 {table['name']} 有 {len(columns_without_desc)} 个字段缺少描述",
                "description": f"字段: {', '.join(c['name'] for c in columns_without_desc[:3])}",
                "severity": "medium",
                "table_id": table_id
            }
            discovered_issues.append(issue)
        
        # 检查命名规范
        for col in columns:
            if col["name"] != col["name"].lower():
                issue = {
                    "title": f"表 {table['name']} 字段 {col['name']} 不符合命名规范",
                    "description": f"字段名应使用小写字母和下划线",
                    "severity": "low",
                    "table_id": table_id
                }
                discovered_issues.append(issue)
    
    # 自动创建问题
    created_issues = []
    issues = load_json(ISSUES_FILE)
    
    for issue in discovered_issues:
        # 检查是否已存在类似问题
        exists = False
        for existing in issues.values():
            if existing["title"] == issue["title"]:
                exists = True
                break
        
        if not exists:
            result = create_issue(issue["title"], issue["description"], issue["severity"], issue.get("table_id"))
            created_issues.append(result)
    
    return created_issues


# ========== 治理报告 ==========

def generate_governance_report() -> dict:
    """生成数据治理报告"""
    issues = load_json(ISSUES_FILE)
    tasks = load_json(TASKS_FILE)
    
    # 问题统计
    issue_status = defaultdict(int)
    issue_severity = defaultdict(int)
    for issue in issues.values():
        issue_status[issue["status"]] += 1
        issue_severity[issue["severity"]] += 1
    
    # 任务统计
    task_status = defaultdict(int)
    for task in tasks.values():
        task_status[task["status"]] += 1
    
    return {
        "generated_at": datetime.now().isoformat(),
        "summary": {
            "total_issues": len(issues),
            "pending_issues": issue_status.get("待处理", 0),
            "resolved_issues": issue_status.get("已解决", 0),
            "total_tasks": len(tasks),
            "completed_tasks": task_status.get("已完成", 0)
        },
        "issues_by_status": dict(issue_status),
        "issues_by_severity": dict(issue_severity),
        "tasks_by_status": dict(task_status)
    }


# ========== 工具定义 ==========
GOVERNANCE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "create_governance_issue",
            "description": "创建数据治理问题",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "问题标题"
                    },
                    "description": {
                        "type": "string",
                        "description": "问题描述"
                    },
                    "severity": {
                        "type": "string",
                        "description": "严重程度：critical、high、medium、low"
                    },
                    "table_id": {
                        "type": "string",
                        "description": "关联的数据表ID（可选）"
                    }
                },
                "required": ["title", "description", "severity"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_governance_issues",
            "description": "获取数据治理问题列表",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "description": "按状态筛选：待处理、处理中、已解决"
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "auto_discover_issues",
            "description": "自动发现数据治理问题",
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
            "name": "create_governance_task",
            "description": "创建数据治理任务",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "任务标题"
                    },
                    "task_type": {
                        "type": "string",
                        "description": "任务类型：整改、规范、培训、审核"
                    },
                    "description": {
                        "type": "string",
                        "description": "任务描述"
                    },
                    "due_date": {
                        "type": "string",
                        "description": "截止日期"
                    }
                },
                "required": ["title", "task_type", "description"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_governance_tasks",
            "description": "获取数据治理任务列表",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "description": "按状态筛选：待开始、进行中、已完成"
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_governance_report",
            "description": "生成数据治理报告",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    }
]


def execute_governance_tool(tool_name: str, arguments: dict) -> str:
    """执行治理工作流工具"""
    try:
        ensure_dir()
        
        if tool_name == "create_governance_issue":
            title = arguments.get("title", "")
            description = arguments.get("description", "")
            severity = arguments.get("severity", "medium")
            table_id = arguments.get("table_id")
            result = create_issue(title, description, severity, table_id)
            return json.dumps(result, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_governance_issues":
            status = arguments.get("status")
            result = get_issues(status=status)
            return json.dumps({"success": True, "issues": result, "total": len(result)}, ensure_ascii=False, indent=2)
        
        elif tool_name == "auto_discover_issues":
            result = auto_discover_issues()
            return json.dumps({"success": True, "discovered": len(result), "issues": result}, ensure_ascii=False, indent=2)
        
        elif tool_name == "create_governance_task":
            title = arguments.get("title", "")
            task_type = arguments.get("task_type", "")
            description = arguments.get("description", "")
            due_date = arguments.get("due_date")
            result = create_governance_task(title, task_type, description, due_date)
            return json.dumps(result, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_governance_tasks":
            status = arguments.get("status")
            result = get_tasks(status=status)
            return json.dumps({"success": True, "tasks": result, "total": len(result)}, ensure_ascii=False, indent=2)
        
        elif tool_name == "generate_governance_report":
            result = generate_governance_report()
            return json.dumps({"success": True, "report": result}, ensure_ascii=False, indent=2)
        
        else:
            return json.dumps({"error": f"未知工具: {tool_name}"}, ensure_ascii=False)
    
    except Exception as e:
        return json.dumps({"error": f"工具执行失败: {str(e)}"}, ensure_ascii=False)
