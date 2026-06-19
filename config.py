# 企业元数据管理平台配置文件

# DeepSeek API配置
DEEPSEEK_API_KEY = "your_api_key_here"
DEEPSEEK_API_BASE = "https://api.deepseek.com"
MODEL_NAME = "deepseek-chat"

# 数据源配置
DATABASE_CONFIGS = {
    "mysql_main": {
        "type": "mysql",
        "host": "localhost",
        "port": 3306,
        "database": "business_db",
        "username": "root",
        "password": ""
    },
    "mysql_log": {
        "type": "mysql",
        "host": "localhost",
        "port": 3307,
        "database": "log_db",
        "username": "root",
        "password": ""
    }
}

# 元数据配置
METADATA_DIR = "metadata_store"
SCHEMA_DIR = "schemas"
LINEAGE_DIR = "lineage_data"

# AI配置
AI_ENABLED = True
AI_ANALYSIS_ENABLED = True

# 服务器配置
HOST = "0.0.0.0"
PORT = 8001

# 日志配置
LOG_ENABLED = True
LOG_FILE = "metadata_platform.log"
