#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据地图可视化模块 - 数据资产分布、血缘关系图、热力图
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional
from collections import defaultdict

VISUAL_DIR = "visual_data"


def ensure_dir():
    """确保目录存在"""
    os.makedirs(VISUAL_DIR, exist_ok=True)


# ========== 数据地图数据 ==========

def get_data_asset_map() -> dict:
    """获取数据资产地图"""
    from metadata_module import METADATA_DICT, DATA_LINEAGE
    
    # 按分类统计
    category_stats = defaultdict(lambda: {"count": 0, "tables": []})
    for table_id, table in METADATA_DICT.items():
        category = table.get("category", "未分类")
        category_stats[category]["count"] += 1
        category_stats[category]["tables"].append({
            "id": table_id,
            "name": table["name"],
            "owner": table.get("owner", ""),
            "sensitivity": table.get("sensitivity", "")
        })
    
    # 按负责人统计
    owner_stats = defaultdict(lambda: {"count": 0, "tables": []})
    for table_id, table in METADATA_DICT.items():
        owner = table.get("owner", "未分配")
        owner_stats[owner]["count"] += 1
        owner_stats[owner]["tables"].append(table["name"])
    
    # 按敏感度统计
    sensitivity_stats = defaultdict(int)
    for table in METADATA_DICT.values():
        sensitivity = table.get("sensitivity", "未标记")
        sensitivity_stats[sensitivity] += 1
    
    return {
        "generated_at": datetime.now().isoformat(),
        "total_tables": len(METADATA_DICT),
        "total_lineage": len(DATA_LINEAGE),
        "category_distribution": dict(category_stats),
        "owner_distribution": dict(owner_stats),
        "sensitivity_distribution": dict(sensitivity_stats)
    }


def get_lineage_graph() -> dict:
    """获取数据血缘关系图"""
    from metadata_module import DATA_LINEAGE, METADATA_DICT
    
    nodes = []
    edges = []
    
    # 添加表节点
    for table_id, table in METADATA_DICT.items():
        nodes.append({
            "id": table_id,
            "label": table["name"],
            "type": "table",
            "category": table.get("category", ""),
            "owner": table.get("owner", "")
        })
    
    # 添加血缘关系
    for lineage_id, lineage in DATA_LINEAGE.items():
        # 添加报表/模型节点
        nodes.append({
            "id": lineage_id,
            "label": lineage["name"],
            "type": lineage.get("type", "report"),
            "owner": lineage.get("owner", "")
        })
        
        # 添加边
        for source in lineage.get("sources", []):
            source_id = source.get("table", "")
            if source_id:
                edges.append({
                    "source": source_id,
                    "target": lineage_id,
                    "type": "feeds"
                })
        
        for downstream in lineage.get("downstream", []):
            edges.append({
                "source": lineage_id,
                "target": downstream,
                "type": "feeds"
            })
    
    return {
        "nodes": nodes,
        "edges": edges,
        "statistics": {
            "total_nodes": len(nodes),
            "total_edges": len(edges)
        }
    }


def get_sensitivity_heatmap() -> dict:
    """获取数据敏感度热力图"""
    from metadata_module import METADATA_DICT
    
    heatmap_data = []
    for table_id, table in METADATA_DICT.items():
        sensitivity = table.get("sensitivity", "内部")
        sensitivity_score = {"机密": 3, "敏感": 2, "内部": 1, "公开": 0}.get(sensitivity, 1)
        
        heatmap_data.append({
            "table": table["name"],
            "category": table.get("category", ""),
            "owner": table.get("owner", ""),
            "sensitivity": sensitivity,
            "score": sensitivity_score,
            "column_count": len(table.get("columns", []))
        })
    
    # 按敏感度排序
    heatmap_data.sort(key=lambda x: x["score"], reverse=True)
    
    return {
        "heatmap": heatmap_data,
        "legend": {
            "机密": {"color": "#F44336", "score": 3},
            "敏感": {"color": "#FF9800", "score": 2},
            "内部": {"color": "#2196F3", "score": 1},
            "公开": {"color": "#4CAF50", "score": 0}
        }
    }


def get_data_quality_heatmap() -> dict:
    """获取数据质量热力图"""
    from metadata_module import METADATA_DICT
    
    heatmap_data = []
    for table_id, table in METADATA_DICT.items():
        columns = table.get("columns", [])
        total_cols = len(columns)
        pk_cols = sum(1 for c in columns if c.get("is_pk"))
        nullable_cols = sum(1 for c in columns if c.get("nullable"))
        
        quality_score = 100
        if pk_cols == 0:
            quality_score -= 20
        if nullable_cols > total_cols * 0.5:
            quality_score -= 10
        
        heatmap_data.append({
            "table": table["name"],
            "category": table.get("category", ""),
            "quality_score": max(0, quality_score),
            "total_columns": total_cols,
            "pk_columns": pk_cols,
            "nullable_columns": nullable_cols
        })
    
    return {
        "heatmap": heatmap_data,
        "legend": {
            "优秀": {"color": "#4CAF50", "min": 80},
            "良好": {"color": "#2196F3", "min": 60},
            "一般": {"color": "#FF9800", "min": 40},
            "较差": {"color": "#F44336", "min": 0}
        }
    }


def get_data_usage_stats() -> dict:
    """获取数据使用统计"""
    from metadata_module import DATA_LINEAGE
    
    usage_stats = defaultdict(int)
    for lineage in DATA_LINEAGE.values():
        for source in lineage.get("sources", []):
            table = source.get("table", "")
            if table:
                usage_stats[table] += 1
    
    return {
        "usage": dict(usage_stats),
        "most_used": sorted(usage_stats.items(), key=lambda x: x[1], reverse=True)[:5],
        "unused": [t for t in usage_stats if usage_stats[t] == 0]
    }


# ========== 工具定义 ==========
VISUAL_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_data_asset_map",
            "description": "获取数据资产地图，展示数据资产分布",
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
            "name": "get_lineage_graph",
            "description": "获取数据血缘关系图",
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
            "name": "get_sensitivity_heatmap",
            "description": "获取数据敏感度热力图",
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
            "name": "get_quality_heatmap",
            "description": "获取数据质量热力图",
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
            "name": "get_usage_stats",
            "description": "获取数据使用统计",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    }
]


def execute_visual_tool(tool_name: str, arguments: dict) -> str:
    """执行可视化工具"""
    try:
        ensure_dir()
        
        if tool_name == "get_data_asset_map":
            result = get_data_asset_map()
            return json.dumps({"success": True, "map": result}, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_lineage_graph":
            result = get_lineage_graph()
            return json.dumps({"success": True, "graph": result}, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_sensitivity_heatmap":
            result = get_sensitivity_heatmap()
            return json.dumps({"success": True, "heatmap": result}, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_quality_heatmap":
            result = get_data_quality_heatmap()
            return json.dumps({"success": True, "heatmap": result}, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_usage_stats":
            result = get_data_usage_stats()
            return json.dumps({"success": True, "stats": result}, ensure_ascii=False, indent=2)
        
        else:
            return json.dumps({"error": f"未知工具: {tool_name}"}, ensure_ascii=False)
    
    except Exception as e:
        return json.dumps({"error": f"工具执行失败: {str(e)}"}, ensure_ascii=False)
