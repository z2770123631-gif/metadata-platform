#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
元数据变更监控模块 - 监控元数据变更，自动通知
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional
from collections import defaultdict

MONITOR_DIR = "monitor_data"
CHANGES_FILE = os.path.join(MONITOR_DIR, "changes.json")
ALERTS_FILE = os.path.join(MONITOR_DIR, "alerts.json")


def ensure_dir():
    """确保目录存在"""
    os.makedirs(MONITOR_DIR, exist_ok=True)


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


# ========== 变更记录 ==========

def record_change(change_type: str, target: str, details: dict) -> dict:
    """记录元数据变更"""
    changes = load_json(CHANGES_FILE)
    
    change_id = f"CHG{len(changes) + 1:06d}"
    
    change = {
        "id": change_id,
        "type": change_type,
        "target": target,
        "details": details,
        "timestamp": datetime.now().isoformat(),
        "status": "已记录"
    }
    
    changes[change_id] = change
    save_json(CHANGES_FILE, changes)
    
    # 检查是否需要告警
    check_alert_rules(change)
    
    return {"success": True, "change_id": change_id}


def get_changes(limit: int = 50) -> List[dict]:
    """获取变更记录"""
    changes = load_json(CHANGES_FILE)
    sorted_changes = sorted(changes.values(), key=lambda x: x["timestamp"], reverse=True)
    return sorted_changes[:limit]


def get_change_detail(change_id: str) -> Optional[dict]:
    """获取变更详情"""
    changes = load_json(CHANGES_FILE)
    return changes.get(change_id)


# ========== 告警规则 ==========

ALERT_RULES = [
    {
        "id": "RULE001",
        "name": "敏感表结构变更",
        "condition": "change_type == 'structure' and sensitivity in ['敏感', '机密']",
        "severity": "high",
        "message": "敏感表结构发生变更，请关注数据安全"
    },
    {
        "id": "RULE002",
        "name": "主键字段删除",
        "condition": "change_type == 'column_delete' and is_pk == True",
        "severity": "critical",
        "message": "主键字段被删除，可能导致数据关联失效"
    },
    {
        "id": "RULE003",
        "name": "新表创建",
        "condition": "change_type == 'table_create'",
        "severity": "low",
        "message": "检测到新表创建，请及时补充元数据"
    }
]


def check_alert_rules(change: dict):
    """检查告警规则"""
    alerts = load_json(ALERTS_FILE)
    
    for rule in ALERT_RULES:
        # 简化的规则检查（实际应用中应使用规则引擎）
        if rule["condition"].split(" == ")[0] == "change_type":
            expected_type = rule["condition"].split(" == ")[1].strip("'\"")
            if change["type"] == expected_type:
                alert_id = f"ALT{len(alerts) + 1:06d}"
                alert = {
                    "id": alert_id,
                    "rule_id": rule["id"],
                    "rule_name": rule["name"],
                    "severity": rule["severity"],
                    "message": rule["message"],
                    "change_id": change["id"],
                    "timestamp": datetime.now().isoformat(),
                    "status": "未处理"
                }
                alerts[alert_id] = alert
    
    save_json(ALERTS_FILE, alerts)


def get_alerts(status: str = None, severity: str = None) -> List[dict]:
    """获取告警列表"""
    alerts = load_json(ALERTS_FILE)
    
    results = []
    for alert in alerts.values():
        if status and alert["status"] != status:
            continue
        if severity and alert["severity"] != severity:
            continue
        results.append(alert)
    
    return sorted(results, key=lambda x: x["timestamp"], reverse=True)


def resolve_alert(alert_id: str, resolver: str, solution: str) -> dict:
    """解决告警"""
    alerts = load_json(ALERTS_FILE)
    
    if alert_id not in alerts:
        return {"success": False, "error": f"未找到告警: {alert_id}"}
    
    alerts[alert_id]["status"] = "已解决"
    alerts[alert_id]["resolver"] = resolver
    alerts[alert_id]["solution"] = solution
    alerts[alert_id]["resolved_at"] = datetime.now().isoformat()
    
    save_json(ALERTS_FILE, alerts)
    return {"success": True, "message": "告警已解决"}


# ========== 监控统计 ==========

def get_monitor_statistics() -> dict:
    """获取监控统计"""
    changes = load_json(CHANGES_FILE)
    alerts = load_json(ALERTS_FILE)
    
    # 变更统计
    today = datetime.now().strftime("%Y-%m-%d")
    today_changes = sum(1 for c in changes.values() if c["timestamp"].startswith(today))
    
    change_types = defaultdict(int)
    for change in changes.values():
        change_types[change["type"]] += 1
    
    # 告警统计
    pending_alerts = sum(1 for a in alerts.values() if a["status"] == "未处理")
    severity_counts = defaultdict(int)
    for alert in alerts.values():
        severity_counts[alert["severity"]] += 1
    
    return {
        "timestamp": datetime.now().isoformat(),
        "changes": {
            "total": len(changes),
            "today": today_changes,
            "by_type": dict(change_types)
        },
        "alerts": {
            "total": len(alerts),
            "pending": pending_alerts,
            "by_severity": dict(severity_counts)
        }
    }


# ========== 工具定义 ==========
MONITOR_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "record_metadata_change",
            "description": "记录元数据变更",
            "parameters": {
                "type": "object",
                "properties": {
                    "change_type": {
                        "type": "string",
                        "description": "变更类型：structure、column_add、column_delete、table_create、table_delete"
                    },
                    "target": {
                        "type": "string",
                        "description": "变更目标（表名或字段名）"
                    },
                    "description": {
                        "type": "string",
                        "description": "变更描述"
                    }
                },
                "required": ["change_type", "target", "description"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_recent_changes",
            "description": "获取最近的元数据变更记录",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "返回数量，默认20"
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_monitor_alerts",
            "description": "获取监控告警",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "description": "按状态筛选：未处理、已解决"
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_monitor_stats",
            "description": "获取监控统计信息",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    }
]


def execute_monitor_tool(tool_name: str, arguments: dict) -> str:
    """执行监控工具"""
    try:
        ensure_dir()
        
        if tool_name == "record_metadata_change":
            change_type = arguments.get("change_type", "")
            target = arguments.get("target", "")
            details = {"description": arguments.get("description", "")}
            result = record_change(change_type, target, details)
            return json.dumps(result, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_recent_changes":
            limit = arguments.get("limit", 20)
            result = get_changes(limit)
            return json.dumps({"success": True, "changes": result, "total": len(result)}, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_monitor_alerts":
            status = arguments.get("status")
            result = get_alerts(status=status)
            return json.dumps({"success": True, "alerts": result, "total": len(result)}, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_monitor_stats":
            result = get_monitor_statistics()
            return json.dumps({"success": True, "statistics": result}, ensure_ascii=False, indent=2)
        
        else:
            return json.dumps({"error": f"未知工具: {tool_name}"}, ensure_ascii=False)
    
    except Exception as e:
        return json.dumps({"error": f"工具执行失败: {str(e)}"}, ensure_ascii=False)
