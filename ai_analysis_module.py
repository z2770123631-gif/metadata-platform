#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI智能分析模块 - 数据质量分析、问题发现、治理建议
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional
from collections import defaultdict

AI_ANALYSIS_DIR = "ai_analysis"
ANALYSIS_REPORT_FILE = os.path.join(AI_ANALYSIS_DIR, "reports.json")


def ensure_dir():
    """确保目录存在"""
    os.makedirs(AI_ANALYSIS_DIR, exist_ok=True)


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


# ========== 数据质量规则 ==========

QUALITY_RULES = {
    "completeness": {
        "name": "完整性检查",
        "description": "检查数据是否存在缺失值",
        "checks": [
            {"name": "主键完整性", "rule": "主键不允许为空", "severity": "critical"},
            {"name": "必填字段完整性", "rule": "必填字段不允许为空", "severity": "high"},
            {"name": "描述完整性", "rule": "表和字段应有描述", "severity": "medium"}
        ]
    },
    "accuracy": {
        "name": "准确性检查",
        "description": "检查数据是否准确有效",
        "checks": [
            {"name": "数据类型匹配", "rule": "字段类型与实际数据匹配", "severity": "high"},
            {"name": "数据格式规范", "rule": "数据格式符合标准", "severity": "medium"},
            {"name": "数值范围合理", "rule": "数值在合理范围内", "severity": "medium"}
        ]
    },
    "consistency": {
        "name": "一致性检查",
        "description": "检查数据是否一致",
        "checks": [
            {"name": "命名一致性", "rule": "命名符合规范", "severity": "medium"},
            {"name": "类型一致性", "rule": "相同含义字段类型一致", "severity": "medium"},
            {"name": "状态值一致性", "rule": "状态值枚举一致", "severity": "low"}
        ]
    },
    "timeliness": {
        "name": "时效性检查",
        "description": "检查数据是否及时更新",
        "checks": [
            {"name": "更新时间", "rule": "数据有更新时间字段", "severity": "medium"},
            {"name": "数据新鲜度", "rule": "数据在合理时间内更新", "severity": "low"}
        ]
    }
}


# ========== AI分析函数 ==========

def analyze_table_quality(table_metadata: dict) -> dict:
    """分析单个表的数据质量"""
    table_id = table_metadata.get("id", "")
    table_name = table_metadata.get("name", "")
    columns = table_metadata.get("columns", [])
    
    issues = []
    score = 100
    
    # 检查主键
    pk_columns = [c for c in columns if c.get("is_pk")]
    if not pk_columns:
        issues.append({
            "type": "missing_pk",
            "severity": "critical",
            "message": "表缺少主键定义",
            "suggestion": "建议为表添加主键字段"
        })
        score -= 20
    
    # 检查描述完整性
    columns_without_desc = [c for c in columns if not c.get("description")]
    if columns_without_desc:
        issues.append({
            "type": "missing_description",
            "severity": "medium",
            "message": f"{len(columns_without_desc)}个字段缺少描述",
            "suggestion": "建议为所有字段添加描述"
        })
        score -= 10
    
    # 检查空值字段
    nullable_pk = [c for c in pk_columns if c.get("nullable")]
    if nullable_pk:
        issues.append({
            "type": "nullable_pk",
            "severity": "critical",
            "message": "主键字段允许为空",
            "suggestion": "主键字段应设置为NOT NULL"
        })
        score -= 15
    
    # 检查命名规范
    for col in columns:
        col_name = col.get("name", "")
        if col_name != col_name.lower():
            issues.append({
                "type": "naming_violation",
                "severity": "low",
                "message": f"字段 {col_name} 不符合小写命名规范",
                "suggestion": f"建议改为 {col_name.lower()}"
            })
            score -= 2
    
    # 检查时间字段
    time_fields = [c for c in columns if "at" in c.get("name", "") or "date" in c.get("name", "")]
    if not time_fields:
        issues.append({
            "type": "missing_timestamp",
            "severity": "low",
            "message": "缺少时间戳字段",
            "suggestion": "建议添加created_at和updated_at字段"
        })
        score -= 5
    
    return {
        "table_id": table_id,
        "table_name": table_name,
        "score": max(0, score),
        "issues": issues,
        "checked_at": datetime.now().isoformat()
    }


def analyze_data_lineage(lineage_data: dict) -> dict:
    """分析数据血缘质量"""
    issues = []
    score = 100
    
    # 检查血缘完整性
    sources = lineage_data.get("sources", [])
    downstream = lineage_data.get("downstream", [])
    
    if not sources:
        issues.append({
            "type": "no_source",
            "severity": "medium",
            "message": "未定义数据来源",
            "suggestion": "建议明确数据来源"
        })
        score -= 15
    
    if not downstream:
        issues.append({
            "type": "no_downstream",
            "severity": "low",
            "message": "未定义下游应用",
            "suggestion": "建议记录数据使用方"
        })
        score -= 5
    
    # 检查转换步骤
    transformations = lineage_data.get("transformations", [])
    if not transformations:
        issues.append({
            "type": "no_transformation",
            "severity": "medium",
            "message": "未记录数据转换步骤",
            "suggestion": "建议记录ETL转换逻辑"
        })
        score -= 10
    
    return {
        "score": max(0, score),
        "issues": issues
    }


def generate_governance_suggestions(analysis_results: List[dict]) -> List[dict]:
    """生成治理建议"""
    suggestions = []
    
    # 统计问题类型
    issue_counts = defaultdict(int)
    for result in analysis_results:
        for issue in result.get("issues", []):
            issue_counts[issue["type"]] += 1
    
    # 生成建议
    if issue_counts.get("missing_pk", 0) > 0:
        suggestions.append({
            "priority": "high",
            "category": "数据标准",
            "title": "完善主键定义",
            "description": f"有{issue_counts['missing_pk']}个表缺少主键",
            "actions": ["为每个表添加主键字段", "确保主键唯一且非空"],
            "expected_impact": "提升数据唯一性和查询效率"
        })
    
    if issue_counts.get("missing_description", 0) > 0:
        suggestions.append({
            "priority": "medium",
            "category": "元数据管理",
            "title": "补充字段描述",
            "description": f"有{issue_counts['missing_description']}个字段缺少描述",
            "actions": ["为所有字段添加中文描述", "建立字段描述审核流程"],
            "expected_impact": "提升数据可理解性"
        })
    
    if issue_counts.get("naming_violation", 0) > 0:
        suggestions.append({
            "priority": "low",
            "category": "命名规范",
            "title": "统一命名规范",
            "description": f"有{issue_counts['naming_violation']}个字段不符合命名规范",
            "actions": ["制定命名规范文档", "新表创建时强制检查"],
            "expected_impact": "提升代码可维护性"
        })
    
    if issue_counts.get("missing_timestamp", 0) > 0:
        suggestions.append({
            "priority": "medium",
            "category": "数据治理",
            "title": "添加时间戳字段",
            "description": f"有{issue_counts['missing_timestamp']}个表缺少时间戳",
            "actions": ["为所有表添加created_at和updated_at", "建立数据变更追踪机制"],
            "expected_impact": "支持数据变更审计"
        })
    
    return suggestions


def run_full_analysis() -> dict:
    """运行完整分析"""
    from metadata_module import METADATA_DICT, DATA_LINEAGE
    
    # 分析每个表
    table_analyses = []
    for table_id, table_meta in METADATA_DICT.items():
        analysis = analyze_table_quality(table_meta)
        table_analyses.append(analysis)
    
    # 分析血缘
    lineage_analyses = []
    for lineage_id, lineage_data in DATA_LINEAGE.items():
        analysis = analyze_data_lineage(lineage_data)
        analysis["lineage_id"] = lineage_id
        analysis["lineage_name"] = lineage_data.get("name", "")
        lineage_analyses.append(analysis)
    
    # 计算总体分数
    table_scores = [a["score"] for a in table_analyses]
    lineage_scores = [a["score"] for a in lineage_analyses]
    
    avg_table_score = sum(table_scores) / len(table_scores) if table_scores else 0
    avg_lineage_score = sum(lineage_scores) / len(lineage_scores) if lineage_scores else 0
    overall_score = (avg_table_score * 0.6 + avg_lineage_score * 0.4)
    
    # 生成治理建议
    suggestions = generate_governance_suggestions(table_analyses)
    
    # 保存报告
    report = {
        "report_id": f"RPT{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "generated_at": datetime.now().isoformat(),
        "overall_score": round(overall_score, 1),
        "table_analysis": {
            "count": len(table_analyses),
            "avg_score": round(avg_table_score, 1),
            "details": table_analyses
        },
        "lineage_analysis": {
            "count": len(lineage_analyses),
            "avg_score": round(avg_lineage_score, 1),
            "details": lineage_analyses
        },
        "suggestions": suggestions,
        "summary": {
            "total_issues": sum(len(a["issues"]) for a in table_analyses),
            "critical_issues": sum(1 for a in table_analyses for i in a["issues"] if i["severity"] == "critical"),
            "high_issues": sum(1 for a in table_analyses for i in a["issues"] if i["severity"] == "high"),
            "medium_issues": sum(1 for a in table_analyses for i in a["issues"] if i["severity"] == "medium"),
            "low_issues": sum(1 for a in table_analyses for i in a["issues"] if i["severity"] == "low")
        }
    }
    
    # 保存报告
    reports = load_json(ANALYSIS_REPORT_FILE)
    reports[report["report_id"]] = report
    save_json(ANALYSIS_REPORT_FILE, reports)
    
    return report


def get_quality_trend() -> dict:
    """获取质量趋势"""
    reports = load_json(ANALYSIS_REPORT_FILE)
    
    if not reports:
        return {"trend": "无历史数据", "data_points": []}
    
    # 按时间排序
    sorted_reports = sorted(reports.values(), key=lambda x: x["generated_at"])
    
    trend_data = []
    for report in sorted_reports[-5:]:  # 最近5次
        trend_data.append({
            "date": report["generated_at"][:10],
            "score": report["overall_score"],
            "issues": report["summary"]["total_issues"]
        })
    
    # 计算趋势
    if len(trend_data) >= 2:
        latest = trend_data[-1]["score"]
        previous = trend_data[-2]["score"]
        trend = "上升" if latest > previous else "下降" if latest < previous else "持平"
    else:
        trend = "数据不足"
    
    return {
        "trend": trend,
        "data_points": trend_data
    }


# ========== 工具定义 ==========
AI_ANALYSIS_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "ai_analyze_quality",
            "description": "AI分析指定数据表的数据质量，发现问题并给出评分",
            "parameters": {
                "type": "object",
                "properties": {
                    "table_id": {
                        "type": "string",
                        "description": "要分析的数据表ID"
                    }
                },
                "required": ["table_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_full_analysis",
            "description": "运行完整的数据质量分析，包括所有表和血缘关系",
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
            "name": "get_governance_suggestions",
            "description": "获取数据治理建议，基于分析结果生成改进建议",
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
            "name": "get_quality_trend",
            "description": "获取数据质量趋势，查看历史质量变化",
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
            "name": "check_specific_rule",
            "description": "检查特定数据质量规则",
            "parameters": {
                "type": "object",
                "properties": {
                    "rule_category": {
                        "type": "string",
                        "description": "规则类别：completeness、accuracy、consistency、timeliness"
                    }
                },
                "required": ["rule_category"]
            }
        }
    }
]


def execute_ai_analysis_tool(tool_name: str, arguments: dict) -> str:
    """执行AI分析工具"""
    try:
        ensure_dir()
        
        if tool_name == "ai_analyze_quality":
            table_id = arguments.get("table_id", "")
            from metadata_module import METADATA_DICT
            table_meta = METADATA_DICT.get(table_id)
            if not table_meta:
                return json.dumps({"error": f"未找到表: {table_id}"}, ensure_ascii=False)
            result = analyze_table_quality(table_meta)
            return json.dumps({"success": True, "analysis": result}, ensure_ascii=False, indent=2)
        
        elif tool_name == "run_full_analysis":
            result = run_full_analysis()
            return json.dumps({"success": True, "report": result}, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_governance_suggestions":
            report = run_full_analysis()
            suggestions = report.get("suggestions", [])
            return json.dumps({"success": True, "suggestions": suggestions}, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_quality_trend":
            result = get_quality_trend()
            return json.dumps({"success": True, "trend": result}, ensure_ascii=False, indent=2)
        
        elif tool_name == "check_specific_rule":
            rule_category = arguments.get("rule_category", "")
            rules = QUALITY_RULES.get(rule_category)
            if not rules:
                return json.dumps({"error": f"未找到规则类别: {rule_category}"}, ensure_ascii=False)
            return json.dumps({"success": True, "rules": rules}, ensure_ascii=False, indent=2)
        
        else:
            return json.dumps({"error": f"未知工具: {tool_name}"}, ensure_ascii=False)
    
    except Exception as e:
        return json.dumps({"error": f"工具执行失败: {str(e)}"}, ensure_ascii=False)
