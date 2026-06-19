#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据分类分级模块 - 自动识别敏感数据，分类分级
"""

import json
import os
import re
from datetime import datetime
from typing import Dict, List, Optional
from collections import defaultdict

CLASSIFICATION_DIR = "classification_data"
RULES_FILE = os.path.join(CLASSIFICATION_DIR, "rules.json")
RESULTS_FILE = os.path.join(CLASSIFICATION_DIR, "results.json")


def ensure_dir():
    """确保目录存在"""
    os.makedirs(CLASSIFICATION_DIR, exist_ok=True)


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


# ========== 分类分级规则 ==========

DEFAULT_RULES = {
    "pii": {
        "name": "个人身份信息(PII)",
        "level": 3,
        "description": "可识别个人身份的信息",
        "patterns": [
            {"field": "id_card", "pattern": r"\d{17}[\dXx]", "name": "身份证号"},
            {"field": "phone", "pattern": r"1[3-9]\d{9}", "name": "手机号"},
            {"field": "email", "pattern": r"[\w.+-]+@[\w-]+\.[\w.]+", "name": "邮箱"},
            {"field": "name", "pattern": r"姓名|名字|name", "name": "姓名"},
            {"field": "address", "pattern": r"地址|住址|address", "name": "地址"}
        ]
    },
    "financial": {
        "name": "财务信息",
        "level": 3,
        "description": "财务相关敏感信息",
        "patterns": [
            {"field": "salary", "pattern": r"薪资|工资|salary", "name": "薪资"},
            {"field": "bank_card", "pattern": r"银行卡|账号|card", "name": "银行卡号"},
            {"field": "price", "pattern": r"价格|金额|amount", "name": "金额信息"},
            {"field": "payment", "pattern": r"支付|付款|payment", "name": "支付信息"}
        ]
    },
    "business": {
        "name": "商业信息",
        "level": 2,
        "description": "商业机密和核心业务数据",
        "patterns": [
            {"field": "customer", "pattern": r"客户|customer", "name": "客户信息"},
            {"field": "order", "pattern": r"订单|order", "name": "订单信息"},
            {"field": "product", "pattern": r"产品|product", "name": "产品信息"},
            {"field": "contract", "pattern": r"合同|contract", "name": "合同信息"}
        ]
    },
    "technical": {
        "name": "技术信息",
        "level": 2,
        "description": "技术架构和系统信息",
        "patterns": [
            {"field": "password", "pattern": r"密码|password|pwd", "name": "密码"},
            {"field": "token", "pattern": r"token|密钥|key", "name": "令牌/密钥"},
            {"field": "api", "pattern": r"api|接口|endpoint", "name": "API信息"},
            {"field": "server", "pattern": r"服务器|server|host", "name": "服务器信息"}
        ]
    },
    "internal": {
        "name": "内部信息",
        "level": 1,
        "description": "一般内部信息",
        "patterns": [
            {"field": "employee", "pattern": r"员工|employee|staff", "name": "员工信息"},
            {"field": "department", "pattern": r"部门|department", "name": "部门信息"},
            {"field": "system", "pattern": r"系统|system", "name": "系统信息"}
        ]
    }
}


# ========== 分类分级函数 ==========

def get_classification_rules() -> dict:
    """获取分类分级规则"""
    rules = load_json(RULES_FILE)
    if not rules:
        rules = DEFAULT_RULES
        save_json(RULES_FILE, rules)
    return rules


def classify_column(column_name: str, column_type: str = "") -> List[dict]:
    """对字段进行分类分级"""
    rules = get_classification_rules()
    classifications = []
    
    column_name_lower = column_name.lower()
    
    for category, rule in rules.items():
        for pattern in rule["patterns"]:
            if re.search(pattern["field"], column_name_lower):
                classifications.append({
                    "category": category,
                    "category_name": rule["name"],
                    "level": rule["level"],
                    "match": pattern["name"],
                    "description": rule["description"]
                })
                break
    
    if not classifications:
        classifications.append({
            "category": "general",
            "category_name": "一般信息",
            "level": 0,
            "match": "未识别",
            "description": "未识别为敏感信息"
        })
    
    return classifications


def classify_table(table_id: str) -> dict:
    """对表进行分类分级"""
    from metadata_module import METADATA_DICT
    
    table = METADATA_DICT.get(table_id)
    if not table:
        return {"error": f"未找到表: {table_id}"}
    
    columns = table.get("columns", [])
    column_classifications = []
    max_level = 0
    categories = set()
    
    for col in columns:
        classification = classify_column(col["name"], col.get("type", ""))
        column_classifications.append({
            "column": col["name"],
            "classifications": classification
        })
        
        for c in classification:
            max_level = max(max_level, c["level"])
            categories.add(c["category_name"])
    
    # 确定表的整体级别
    level_names = {0: "公开", 1: "内部", 2: "敏感", 3: "机密"}
    
    return {
        "table_id": table_id,
        "table_name": table["name"],
        "overall_level": max_level,
        "overall_level_name": level_names.get(max_level, "未知"),
        "categories": list(categories),
        "column_classifications": column_classifications,
        "risk_score": max_level * 25,
        "recommendations": generate_recommendations(max_level, categories)
    }


def generate_recommendations(level: int, categories: set) -> List[str]:
    """生成保护建议"""
    recommendations = []
    
    if level >= 3:
        recommendations.append("建议对敏感字段进行加密存储")
        recommendations.append("建议实施严格的访问控制")
        recommendations.append("建议记录数据访问日志")
    
    if level >= 2:
        recommendations.append("建议限制数据导出权限")
        recommendations.append("建议定期进行安全审计")
    
    if "个人身份信息(PII)" in categories:
        recommendations.append("建议对PII数据进行脱敏处理")
    
    if "财务信息" in categories:
        recommendations.append("建议财务数据仅授权财务人员访问")
    
    if "技术信息" in categories:
        recommendations.append("建议技术信息仅在内部系统使用")
    
    if not recommendations:
        recommendations.append("当前数据安全级别较低，建议保持现有保护措施")
    
    return recommendations


def auto_classify_all() -> dict:
    """自动分类所有数据表"""
    from metadata_module import METADATA_DICT
    
    results = {}
    for table_id in METADATA_DICT.keys():
        result = classify_table(table_id)
        results[table_id] = result
    
    # 保存结果
    save_json(RESULTS_FILE, results)
    
    # 统计
    level_counts = defaultdict(int)
    for result in results.values():
        level_counts[result.get("overall_level_name", "未知")] += 1
    
    return {
        "success": True,
        "classified_tables": len(results),
        "level_distribution": dict(level_counts),
        "details": results
    }


def get_classification_summary() -> dict:
    """获取分类分级摘要"""
    results = load_json(RESULTS_FILE)
    
    if not results:
        result = auto_classify_all()
        results = result.get("details", {})
    
    total = len(results)
    level_counts = defaultdict(int)
    category_counts = defaultdict(int)
    
    for result in results.values():
        level_counts[result.get("overall_level_name", "未知")] += 1
        for cat in result.get("categories", []):
            category_counts[cat] += 1
    
    return {
        "total_tables": total,
        "level_distribution": dict(level_counts),
        "category_distribution": dict(category_counts),
        "high_risk_tables": [r["table_name"] for r in results.values() if r.get("overall_level", 0) >= 3]
    }


# ========== 工具定义 ==========
CLASSIFICATION_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "classify_table",
            "description": "对指定数据表进行分类分级",
            "parameters": {
                "type": "object",
                "properties": {
                    "table_id": {
                        "type": "string",
                        "description": "数据表ID"
                    }
                },
                "required": ["table_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "auto_classify_all",
            "description": "自动分类所有数据表",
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
            "name": "get_classification_summary",
            "description": "获取分类分级摘要",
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
            "name": "get_classification_rules",
            "description": "获取分类分级规则",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    }
]


def execute_classification_tool(tool_name: str, arguments: dict) -> str:
    """执行分类分级工具"""
    try:
        ensure_dir()
        
        if tool_name == "classify_table":
            table_id = arguments.get("table_id", "")
            result = classify_table(table_id)
            return json.dumps({"success": True, "classification": result}, ensure_ascii=False, indent=2)
        
        elif tool_name == "auto_classify_all":
            result = auto_classify_all()
            return json.dumps(result, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_classification_summary":
            result = get_classification_summary()
            return json.dumps({"success": True, "summary": result}, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_classification_rules":
            result = get_classification_rules()
            return json.dumps({"success": True, "rules": result}, ensure_ascii=False, indent=2)
        
        else:
            return json.dumps({"error": f"未知工具: {tool_name}"}, ensure_ascii=False)
    
    except Exception as e:
        return json.dumps({"error": f"工具执行失败: {str(e)}"}, ensure_ascii=False)
