#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据源连接器模块 - 支持MySQL、PostgreSQL、SQLite等多种数据源
"""

import json
import os
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Any

CONNECTOR_DIR = "connector_data"
CONNECTIONS_FILE = os.path.join(CONNECTOR_DIR, "connections.json")


def ensure_dir():
    """确保目录存在"""
    os.makedirs(CONNECTOR_DIR, exist_ok=True)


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


# ========== 数据源类型定义 ==========

SOURCE_TYPES = {
    "mysql": {
        "name": "MySQL",
        "description": "MySQL数据库",
        "default_port": 3306,
        "driver": "pymysql"
    },
    "postgresql": {
        "name": "PostgreSQL",
        "description": "PostgreSQL数据库",
        "default_port": 5432,
        "driver": "psycopg2"
    },
    "sqlite": {
        "name": "SQLite",
        "description": "SQLite轻量级数据库",
        "default_port": None,
        "driver": "sqlite3"
    },
    "mssql": {
        "name": "SQL Server",
        "description": "Microsoft SQL Server",
        "default_port": 1433,
        "driver": "pymssql"
    },
    "oracle": {
        "name": "Oracle",
        "description": "Oracle数据库",
        "default_port": 1521,
        "driver": "cx_Oracle"
    }
}


# ========== 数据源连接管理 ==========

def add_connection(config: dict) -> dict:
    """添加数据源连接"""
    connections = load_json(CONNECTIONS_FILE)
    
    conn_id = config.get("id", f"conn_{len(connections) + 1:04d}")
    
    connections[conn_id] = {
        "id": conn_id,
        "name": config.get("name", ""),
        "type": config.get("type", "mysql"),
        "host": config.get("host", "localhost"),
        "port": config.get("port", 3306),
        "database": config.get("database", ""),
        "username": config.get("username", ""),
        "status": "未连接",
        "created_at": datetime.now().isoformat(),
        "last_connected": None
    }
    
    save_json(CONNECTIONS_FILE, connections)
    return {"success": True, "connection_id": conn_id, "message": f"数据源 {config.get('name')} 已添加"}


def get_connection(conn_id: str) -> Optional[dict]:
    """获取数据源连接"""
    connections = load_json(CONNECTIONS_FILE)
    return connections.get(conn_id)


def list_connections() -> List[dict]:
    """列出所有数据源连接"""
    connections = load_json(CONNECTIONS_FILE)
    return [{"id": c["id"], "name": c["name"], "type": c["type"], 
             "status": c["status"], "database": c["database"]}
            for c in connections.values()]


def delete_connection(conn_id: str) -> dict:
    """删除数据源连接"""
    connections = load_json(CONNECTIONS_FILE)
    if conn_id in connections:
        del connections[conn_id]
        save_json(CONNECTIONS_FILE, connections)
        return {"success": True, "message": "数据源已删除"}
    return {"success": False, "error": f"未找到连接: {conn_id}"}


# ========== 元数据采集 ==========

def collect_sqlite_metadata(db_path: str) -> dict:
    """从SQLite数据库采集元数据"""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 获取所有表
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        
        metadata = {"tables": [], "database": os.path.basename(db_path)}
        
        for (table_name,) in tables:
            # 获取表信息
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()
            
            table_info = {
                "name": table_name,
                "columns": []
            }
            
            for col in columns:
                col_id, col_name, col_type, not_null, default, is_pk = col
                table_info["columns"].append({
                    "name": col_name,
                    "type": col_type,
                    "nullable": not not_null,
                    "is_pk": bool(is_pk),
                    "default": default
                })
            
            # 获取行数
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            row_count = cursor.fetchone()[0]
            table_info["row_count"] = row_count
            
            metadata["tables"].append(table_info)
        
        conn.close()
        return {"success": True, "metadata": metadata}
        
    except Exception as e:
        return {"success": False, "error": str(e)}


def collect_csv_metadata(file_path: str) -> dict:
    """从CSV文件采集元数据"""
    try:
        import csv
        
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            headers = next(reader)
            row_count = sum(1 for _ in reader)
        
        columns = []
        for i, header in enumerate(headers):
            columns.append({
                "name": header,
                "type": "VARCHAR",
                "position": i + 1
            })
        
        metadata = {
            "tables": [{
                "name": os.path.basename(file_path),
                "columns": columns,
                "row_count": row_count
            }],
            "source": file_path
        }
        
        return {"success": True, "metadata": metadata}
        
    except Exception as e:
        return {"success": False, "error": str(e)}


def collect_json_metadata(file_path: str) -> dict:
    """从JSON文件采集元数据"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if isinstance(data, list) and data:
            # JSON数组
            sample = data[0]
            columns = []
            for key, value in sample.items():
                col_type = type(value).__name__
                columns.append({
                    "name": key,
                    "type": col_type,
                    "sample": str(value)[:50]
                })
            
            metadata = {
                "tables": [{
                    "name": os.path.basename(file_path),
                    "columns": columns,
                    "row_count": len(data)
                }],
                "source": file_path
            }
        elif isinstance(data, dict):
            # JSON对象
            columns = []
            for key, value in data.items():
                col_type = type(value).__name__
                columns.append({
                    "name": key,
                    "type": col_type,
                    "sample": str(value)[:50]
                })
            
            metadata = {
                "tables": [{
                    "name": os.path.basename(file_path),
                    "columns": columns,
                    "row_count": 1
                }],
                "source": file_path
            }
        else:
            return {"success": False, "error": "不支持的JSON格式"}
        
        return {"success": True, "metadata": metadata}
        
    except Exception as e:
        return {"success": False, "error": str(e)}


def collect_metadata(source_type: str, source_path: str) -> dict:
    """根据数据源类型采集元数据"""
    collectors = {
        "sqlite": collect_sqlite_metadata,
        "csv": collect_csv_metadata,
        "json": collect_json_metadata
    }
    
    collector = collectors.get(source_type)
    if not collector:
        return {"success": False, "error": f"不支持的数据源类型: {source_type}"}
    
    result = collector(source_path)
    
    if result.get("success"):
        # 保存采集结果
        from metadata_module import METADATA_DICT, save_metadata_dict
        metadata = result["metadata"]
        
        for table in metadata.get("tables", []):
            table_id = f"ext_{table['name']}"
            METADATA_DICT[table_id] = {
                "id": table_id,
                "name": table["name"],
                "description": f"外部数据源: {table['name']}",
                "category": "外部数据",
                "owner": "数据集成",
                "sensitivity": "内部",
                "columns": [
                    {
                        "name": col["name"],
                        "type": col.get("type", "VARCHAR"),
                        "description": f"字段{col['name']}",
                        "is_pk": col.get("is_pk", False),
                        "nullable": col.get("nullable", True)
                    }
                    for col in table.get("columns", [])
                ],
                "row_count": table.get("row_count", 0),
                "source_type": source_type,
                "source_path": source_path
            }
        
        from metadata_module import save_metadata_dict as save_dict
        save_dict(METADATA_DICT)
    
    return result


# ========== 工具定义 ==========
CONNECTOR_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "add_data_source",
            "description": "添加新的数据源连接",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "数据源名称"
                    },
                    "type": {
                        "type": "string",
                        "description": "数据源类型：mysql、postgresql、sqlite、csv、json"
                    },
                    "path": {
                        "type": "string",
                        "description": "数据库路径或文件路径"
                    }
                },
                "required": ["name", "type", "path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_data_sources",
            "description": "列出所有数据源连接",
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
            "name": "collect_metadata",
            "description": "从数据源采集元数据",
            "parameters": {
                "type": "object",
                "properties": {
                    "source_type": {
                        "type": "string",
                        "description": "数据源类型：sqlite、csv、json"
                    },
                    "source_path": {
                        "type": "string",
                        "description": "数据源路径"
                    }
                },
                "required": ["source_type", "source_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_data_source",
            "description": "删除数据源连接",
            "parameters": {
                "type": "object",
                "properties": {
                    "source_id": {
                        "type": "string",
                        "description": "数据源ID"
                    }
                },
                "required": ["source_id"]
            }
        }
    }
]


def execute_connector_tool(tool_name: str, arguments: dict) -> str:
    """执行数据源连接器工具"""
    try:
        ensure_dir()
        
        if tool_name == "add_data_source":
            result = add_connection(arguments)
            return json.dumps(result, ensure_ascii=False, indent=2)
        
        elif tool_name == "list_data_sources":
            result = list_connections()
            return json.dumps({"success": True, "sources": result, "total": len(result)}, ensure_ascii=False, indent=2)
        
        elif tool_name == "collect_metadata":
            source_type = arguments.get("source_type", "")
            source_path = arguments.get("source_path", "")
            result = collect_metadata(source_type, source_path)
            return json.dumps(result, ensure_ascii=False, indent=2)
        
        elif tool_name == "delete_data_source":
            source_id = arguments.get("source_id", "")
            result = delete_connection(source_id)
            return json.dumps(result, ensure_ascii=False)
        
        else:
            return json.dumps({"error": f"未知工具: {tool_name}"}, ensure_ascii=False)
    
    except Exception as e:
        return json.dumps({"error": f"工具执行失败: {str(e)}"}, ensure_ascii=False)
