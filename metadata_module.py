#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
元数据管理模块 - 元数据采集、存储、分析、血缘
"""

import json
import os
import hashlib
from datetime import datetime
from typing import Dict, List, Optional, Any
from collections import defaultdict

METADATA_DIR = "metadata_store"
SCHEMA_DIR = "schemas"
LINEAGE_DIR = "lineage_data"


def ensure_dirs():
    """确保目录存在"""
    os.makedirs(METADATA_DIR, exist_ok=True)
    os.makedirs(SCHEMA_DIR, exist_ok=True)
    os.makedirs(LINEAGE_DIR, exist_ok=True)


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
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ========== 元数据字典 ==========

METADATA_DICT = {
    "customer": {
        "id": "customer",
        "name": "客户表",
        "description": "存储客户基本信息",
        "category": "核心业务",
        "owner": "销售部",
        "sensitivity": "敏感",
        "retention": "永久",
        "columns": [
            {"name": "customer_id", "type": "VARCHAR(32)", "description": "客户唯一标识", "is_pk": True, "nullable": False},
            {"name": "customer_name", "type": "VARCHAR(100)", "description": "客户名称", "is_pk": False, "nullable": False},
            {"name": "phone", "type": "VARCHAR(20)", "description": "联系电话", "is_pk": False, "nullable": True},
            {"name": "email", "type": "VARCHAR(100)", "description": "电子邮箱", "is_pk": False, "nullable": True},
            {"name": "address", "type": "TEXT", "description": "地址信息", "is_pk": False, "nullable": True},
            {"name": "created_at", "type": "DATETIME", "description": "创建时间", "is_pk": False, "nullable": False},
            {"name": "updated_at", "type": "DATETIME", "description": "更新时间", "is_pk": False, "nullable": True}
        ],
        "tags": ["客户", "核心业务", "敏感数据"]
    },
    "product": {
        "id": "product",
        "name": "产品表",
        "description": "存储产品信息",
        "category": "核心业务",
        "owner": "产品部",
        "sensitivity": "内部",
        "retention": "永久",
        "columns": [
            {"name": "product_id", "type": "VARCHAR(32)", "description": "产品唯一标识", "is_pk": True, "nullable": False},
            {"name": "product_name", "type": "VARCHAR(200)", "description": "产品名称", "is_pk": False, "nullable": False},
            {"name": "category", "type": "VARCHAR(50)", "description": "产品分类", "is_pk": False, "nullable": False},
            {"name": "price", "type": "DECIMAL(10,2)", "description": "产品价格", "is_pk": False, "nullable": False},
            {"name": "status", "type": "VARCHAR(20)", "description": "产品状态", "is_pk": False, "nullable": False},
            {"name": "description", "type": "TEXT", "description": "产品描述", "is_pk": False, "nullable": True},
            {"name": "created_at", "type": "DATETIME", "description": "创建时间", "is_pk": False, "nullable": False}
        ],
        "tags": ["产品", "核心业务"]
    },
    "order": {
        "id": "order",
        "name": "订单表",
        "description": "存储订单信息",
        "category": "交易业务",
        "owner": "销售部",
        "sensitivity": "敏感",
        "retention": "5年",
        "columns": [
            {"name": "order_id", "type": "VARCHAR(32)", "description": "订单唯一标识", "is_pk": True, "nullable": False},
            {"name": "customer_id", "type": "VARCHAR(32)", "description": "客户ID", "is_pk": False, "nullable": False},
            {"name": "total_amount", "type": "DECIMAL(10,2)", "description": "订单总金额", "is_pk": False, "nullable": False},
            {"name": "status", "type": "VARCHAR(20)", "description": "订单状态", "is_pk": False, "nullable": False},
            {"name": "payment_method", "type": "VARCHAR(20)", "description": "支付方式", "is_pk": False, "nullable": True},
            {"name": "created_at", "type": "DATETIME", "description": "下单时间", "is_pk": False, "nullable": False},
            {"name": "updated_at", "type": "DATETIME", "description": "更新时间", "is_pk": False, "nullable": True}
        ],
        "tags": ["订单", "交易", "敏感数据"]
    },
    "employee": {
        "id": "employee",
        "name": "员工表",
        "description": "存储员工信息",
        "category": "人事管理",
        "owner": "人力资源部",
        "sensitivity": "机密",
        "retention": "离职后3年",
        "columns": [
            {"name": "emp_id", "type": "VARCHAR(32)", "description": "员工工号", "is_pk": True, "nullable": False},
            {"name": "emp_name", "type": "VARCHAR(50)", "description": "员工姓名", "is_pk": False, "nullable": False},
            {"name": "department", "type": "VARCHAR(50)", "description": "所属部门", "is_pk": False, "nullable": False},
            {"name": "position", "type": "VARCHAR(50)", "description": "职位", "is_pk": False, "nullable": False},
            {"name": "salary", "type": "DECIMAL(10,2)", "description": "薪资", "is_pk": False, "nullable": True},
            {"name": "hire_date", "type": "DATE", "description": "入职日期", "is_pk": False, "nullable": False},
            {"name": "email", "type": "VARCHAR(100)", "description": "工作邮箱", "is_pk": False, "nullable": True}
        ],
        "tags": ["员工", "人事", "机密数据"]
    },
    "log": {
        "id": "log",
        "name": "系统日志表",
        "description": "存储系统操作日志",
        "category": "运维监控",
        "owner": "IT部门",
        "sensitivity": "内部",
        "retention": "1年",
        "columns": [
            {"name": "log_id", "type": "BIGINT", "description": "日志ID", "is_pk": True, "nullable": False},
            {"name": "user_id", "type": "VARCHAR(32)", "description": "操作用户", "is_pk": False, "nullable": False},
            {"name": "action", "type": "VARCHAR(50)", "description": "操作类型", "is_pk": False, "nullable": False},
            {"name": "resource", "type": "VARCHAR(100)", "description": "操作资源", "is_pk": False, "nullable": False},
            {"name": "detail", "type": "TEXT", "description": "操作详情", "is_pk": False, "nullable": True},
            {"name": "ip_address", "type": "VARCHAR(50)", "description": "IP地址", "is_pk": False, "nullable": True},
            {"name": "created_at", "type": "DATETIME", "description": "操作时间", "is_pk": False, "nullable": False}
        ],
        "tags": ["日志", "运维", "内部数据"]
    }
}


# ========== 数据标准 ==========

DATA_STANDARDS = {
    "naming": {
        "name": "命名规范",
        "description": "数据库和字段命名规则",
        "rules": [
            {"rule": "表名使用小写字母和下划线", "example": "customer_order"},
            {"rule": "字段名使用小写字母和下划线", "example": "created_at"},
            {"rule": "主键字段以_id结尾", "example": "customer_id"},
            {"rule": "外键字段引用表名_id", "example": "order_id"},
            {"rule": "布尔字段以is_开头", "example": "is_active"},
            {"rule": "时间字段使用_at或_date结尾", "example": "created_at, hire_date"}
        ]
    },
    "type": {
        "name": "数据类型规范",
        "description": "字段数据类型选择标准",
        "rules": [
            {"rule": "主键使用VARCHAR(32)", "example": "CHAR(32)或UUID"},
            {"rule": "字符串使用VARCHAR", "example": "VARCHAR(100)"},
            {"rule": "大文本使用TEXT", "example": "文章内容、描述"},
            {"rule": "金额使用DECIMAL", "example": "DECIMAL(10,2)"},
            {"rule": "时间使用DATETIME", "example": "创建时间、更新时间"},
            {"rule": "状态使用VARCHAR(20)", "example": "active, inactive"}
        ]
    },
    "quality": {
        "name": "数据质量规范",
        "description": "数据质量检查标准",
        "rules": [
            {"rule": "必填字段不允许NULL", "check": "NOT NULL约束"},
            {"rule": "主键必须唯一", "check": "UNIQUE约束"},
            {"rule": "外键必须引用有效记录", "check": "FOREIGN KEY约束"},
            {"rule": "字符串长度不超过定义", "check": "VARCHAR长度限制"},
            {"rule": "数值范围必须合理", "check": "CHECK约束"}
        ]
    },
    "security": {
        "name": "数据安全规范",
        "description": "敏感数据保护标准",
        "rules": [
            {"rule": "敏感字段必须加密存储", "example": "手机号、身份证号"},
            {"rule": "访问敏感数据需要授权", "check": "权限控制"},
            {"rule": "敏感数据传输需要加密", "check": "HTTPS"},
            {"rule": "日志中不允许记录敏感数据", "check": "日志脱敏"},
            {"rule": "定期清理过期数据", "check": "数据保留策略"}
        ]
    }
}


# ========== 数据血缘 ==========

DATA_LINEAGE = {
    "customer_report": {
        "id": "customer_report",
        "name": "客户分析报表",
        "description": "基于客户数据生成的分析报表",
        "type": "report",
        "owner": "数据分析部",
        "sources": [
            {"table": "customer", "fields": ["customer_id", "customer_name", "phone", "email"]},
            {"table": "order", "fields": ["customer_id", "total_amount", "created_at"]}
        ],
        "transformations": [
            {"type": "join", "description": "关联客户和订单表"},
            {"type": "aggregate", "description": "按客户汇总订单金额"},
            {"type": "filter", "description": "过滤最近30天订单"}
        ],
        "downstream": ["monthly_report", "customer_segmentation"]
    },
    "monthly_report": {
        "id": "monthly_report",
        "name": "月度销售报表",
        "description": "月度销售汇总报表",
        "type": "report",
        "owner": "销售部",
        "sources": [
            {"table": "order", "fields": ["order_id", "total_amount", "created_at", "status"]}
        ],
        "transformations": [
            {"type": "aggregate", "description": "按月汇总销售额"},
            {"type": "calculate", "description": "计算同比增长率"}
        ],
        "downstream": ["executive_dashboard"]
    },
    "executive_dashboard": {
        "id": "executive_dashboard",
        "name": "高管驾驶舱",
        "description": "高管决策支持仪表盘",
        "type": "dashboard",
        "owner": "总裁办",
        "sources": [
            {"table": "customer_report", "type": "report"},
            {"table": "monthly_report", "type": "report"}
        ],
        "transformations": [
            {"type": "merge", "description": "合并多个报表数据"},
            {"type": "visualize", "description": "生成可视化图表"}
        ],
        "downstream": []
    },
    "customer_segmentation": {
        "id": "customer_segmentation",
        "name": "客户分群模型",
        "description": "基于客户行为的分群模型",
        "type": "model",
        "owner": "数据科学部",
        "sources": [
            {"table": "customer", "fields": ["customer_id", "customer_name"]},
            {"table": "order", "fields": ["customer_id", "total_amount", "created_at"]}
        ],
        "transformations": [
            {"type": "feature", "description": "提取客户特征"},
            {"type": "cluster", "description": "K-Means聚类分群"}
        ],
        "downstream": ["marketing_campaign"]
    }
}


# ========== 元数据管理函数 ==========

def get_all_tables() -> List[dict]:
    """获取所有数据表元数据"""
    return [{"id": t["id"], "name": t["name"], "description": t["description"], 
             "category": t["category"], "owner": t["owner"], "column_count": len(t["columns"])}
            for t in METADATA_DICT.values()]


def get_table_metadata(table_id: str) -> Optional[dict]:
    """获取表元数据"""
    return METADATA_DICT.get(table_id)


def search_tables(query: str) -> List[dict]:
    """搜索数据表"""
    results = []
    for table in METADATA_DICT.values():
        if query.lower() in table["name"].lower() or \
           query.lower() in table["description"].lower() or \
           any(query.lower() in tag.lower() for tag in table.get("tags", [])):
            results.append(table)
    return results


def get_column_metadata(table_id: str, column_name: str) -> Optional[dict]:
    """获取字段元数据"""
    table = METADATA_DICT.get(table_id)
    if table:
        for col in table["columns"]:
            if col["name"] == column_name:
                return col
    return None


def get_data_standards(category: str = None) -> dict:
    """获取数据标准"""
    if category:
        return DATA_STANDARDS.get(category, {})
    return DATA_STANDARDS


def get_table_lineage(table_id: str) -> dict:
    """获取表血缘"""
    # 查找涉及该表的血缘关系
    upstream = []
    downstream = []
    
    for lineage_id, lineage in DATA_LINEAGE.items():
        # 检查上游
        for source in lineage.get("sources", []):
            if source.get("table") == table_id:
                upstream.append({
                    "id": lineage_id,
                    "name": lineage["name"],
                    "type": lineage["type"]
                })
        
        # 检查下游
        if table_id in lineage.get("downstream", []):
            downstream.append({
                "id": lineage_id,
                "name": lineage["name"],
                "type": lineage["type"]
            })
    
    return {
        "table_id": table_id,
        "upstream": upstream,
        "downstream": downstream
    }


def get_all_lineage() -> List[dict]:
    """获取所有血缘关系"""
    return [{"id": l["id"], "name": l["name"], "description": l["description"],
             "type": l["type"], "owner": l["owner"],
             "source_count": len(l.get("sources", [])),
             "downstream_count": len(l.get("downstream", []))}
            for l in DATA_LINEAGE.values()]


def analyze_data_quality(table_id: str) -> dict:
    """分析数据质量"""
    table = METADATA_DICT.get(table_id)
    if not table:
        return {"error": f"未找到表: {table_id}"}
    
    # 模拟数据质量分析
    columns = table.get("columns", [])
    total_columns = len(columns)
    pk_columns = sum(1 for c in columns if c.get("is_pk"))
    nullable_columns = sum(1 for c in columns if c.get("nullable"))
    
    return {
        "table_id": table_id,
        "table_name": table["name"],
        "quality_score": 85,  # 模拟质量评分
        "metrics": {
            "total_columns": total_columns,
            "pk_columns": pk_columns,
            "nullable_columns": nullable_columns,
            "completeness": 90,
            "accuracy": 85,
            "consistency": 88
        },
        "issues": [
            {"type": "missing_description", "severity": "medium", "message": "部分字段缺少描述"},
            {"type": "no_index", "severity": "low", "message": "建议为常用查询字段添加索引"}
        ],
        "recommendations": [
            "建议为phone字段添加唯一约束",
            "建议为email字段添加索引",
            "建议增加数据验证规则"
        ]
    }


def generate_metadata_report() -> dict:
    """生成元数据报告"""
    tables = get_all_tables()
    lineage = get_all_lineage()
    
    # 统计信息
    category_stats = defaultdict(int)
    owner_stats = defaultdict(int)
    total_columns = 0
    
    for table in METADATA_DICT.values():
        category_stats[table["category"]] += 1
        owner_stats[table["owner"]] += 1
        total_columns += len(table.get("columns", []))
    
    # 数据质量统计
    quality_scores = {}
    for table_id in METADATA_DICT.keys():
        quality = analyze_data_quality(table_id)
        quality_scores[table_id] = quality.get("quality_score", 0)
    
    avg_quality = sum(quality_scores.values()) / len(quality_scores) if quality_scores else 0
    
    return {
        "generated_at": datetime.now().isoformat(),
        "summary": {
            "total_tables": len(tables),
            "total_columns": total_columns,
            "total_lineage": len(lineage),
            "avg_quality_score": round(avg_quality, 1)
        },
        "category_distribution": dict(category_stats),
        "owner_distribution": dict(owner_stats),
        "quality_scores": quality_scores,
        "top_quality": sorted(quality_scores.items(), key=lambda x: x[1], reverse=True)[:3],
        "low_quality": sorted(quality_scores.items(), key=lambda x: x[1])[:3]
    }


# ========== 工具定义 ==========
METADATA_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_tables",
            "description": "列出所有数据表元数据",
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
            "name": "get_table_info",
            "description": "获取指定数据表的元数据详情",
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
            "name": "search_tables",
            "description": "搜索数据表",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索关键词"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_data_standards",
            "description": "获取数据标准规范",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "标准类别：naming、type、quality、security"
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_table_lineage",
            "description": "获取数据血缘关系",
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
            "name": "analyze_data_quality",
            "description": "分析数据质量",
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
            "name": "generate_metadata_report",
            "description": "生成元数据综合报告",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    }
]


def execute_metadata_tool(tool_name: str, arguments: dict) -> str:
    """执行元数据工具"""
    try:
        ensure_dirs()
        
        if tool_name == "list_tables":
            result = get_all_tables()
            return json.dumps({"success": True, "tables": result, "total": len(result)}, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_table_info":
            table_id = arguments.get("table_id", "")
            result = get_table_metadata(table_id)
            if result:
                return json.dumps({"success": True, "table": result}, ensure_ascii=False, indent=2)
            else:
                return json.dumps({"success": False, "error": f"未找到表: {table_id}"}, ensure_ascii=False)
        
        elif tool_name == "search_tables":
            query = arguments.get("query", "")
            result = search_tables(query)
            return json.dumps({"success": True, "results": result, "total": len(result)}, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_data_standards":
            category = arguments.get("category")
            result = get_data_standards(category)
            return json.dumps({"success": True, "standards": result}, ensure_ascii=False, indent=2)
        
        elif tool_name == "get_table_lineage":
            table_id = arguments.get("table_id", "")
            result = get_table_lineage(table_id)
            return json.dumps({"success": True, "lineage": result}, ensure_ascii=False, indent=2)
        
        elif tool_name == "analyze_data_quality":
            table_id = arguments.get("table_id", "")
            result = analyze_data_quality(table_id)
            return json.dumps({"success": True, "analysis": result}, ensure_ascii=False, indent=2)
        
        elif tool_name == "generate_metadata_report":
            result = generate_metadata_report()
            return json.dumps({"success": True, "report": result}, ensure_ascii=False, indent=2)
        
        else:
            return json.dumps({"error": f"未知工具: {tool_name}"}, ensure_ascii=False)
    
    except Exception as e:
        return json.dumps({"error": f"工具执行失败: {str(e)}"}, ensure_ascii=False)
