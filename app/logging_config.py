"""日志配置"""
import logging
import logging.handlers
import os
from pathlib import Path

# 创建日志目录
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)


def configure_logging():
    """配置应用日志"""
    # 获取根日志
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    # 清除现有的handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # 日志格式
    log_format = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # 1. 控制台处理器 (Console Handler)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(log_format)
    root_logger.addHandler(console_handler)

    # 2. 文件处理器 (File Handler) - 所有日志
    file_handler = logging.handlers.RotatingFileHandler(
        filename=LOG_DIR / "app.log",
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(log_format)
    root_logger.addHandler(file_handler)

    # 3. 爬虫专用日志文件
    crawler_handler = logging.handlers.RotatingFileHandler(
        filename=LOG_DIR / "crawler.log",
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding='utf-8'
    )
    crawler_handler.setLevel(logging.DEBUG)
    crawler_handler.setFormatter(log_format)

    # 只对爬虫日志应用
    crawler_logger = logging.getLogger("app.services")
    crawler_logger.addHandler(crawler_handler)

    return root_logger


# 初始化日志配置
logger = configure_logging()
