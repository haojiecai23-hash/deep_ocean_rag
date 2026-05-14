# 日志配置模块
import logging
import logging.handlers
import os
import sys
from datetime import datetime

class LoggerConfig:
    """统一的日志配置类"""
    
    def __init__(self, log_level=logging.INFO):
        """初始化日志配置
        
        Args:
            log_level: 日志级别，默认INFO
        """
        self.log_level = log_level
        self.log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
        self._setup_log_directory()
        self._setup_logger()
    
    def _setup_log_directory(self):
        """创建日志目录"""
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir, exist_ok=True)
    
    def _setup_logger(self):
        """配置根日志记录器"""
        # 创建根日志记录器
        root_logger = logging.getLogger()
        root_logger.setLevel(self.log_level)
        
        # 清除现有处理器
        root_logger.handlers.clear()
        
        # 格式化日志
        log_format = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
        )
        
        # 控制台处理器 - 使用UTF-8编码避免emoji输出错误
        if sys.platform == 'win32':
            # Windows系统需要特殊处理
            try:
                import io
                console_stream = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
                console_handler = logging.StreamHandler(console_stream)
            except:
                # 如果失败，使用默认方式，但过滤掉emoji
                console_handler = logging.StreamHandler(sys.stdout)
        else:
            console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(self.log_level)
        console_handler.setFormatter(log_format)
        root_logger.addHandler(console_handler)
        
        # 文件处理器 - 普通日志，使用UTF-8编码
        current_date = datetime.now().strftime('%Y-%m-%d')
        info_log_file = os.path.join(self.log_dir, f'info_{current_date}.log')
        info_handler = logging.handlers.RotatingFileHandler(
            info_log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8'  # 添加UTF-8编码
        )
        info_handler.setLevel(logging.INFO)
        info_handler.setFormatter(log_format)
        root_logger.addHandler(info_handler)
        
        # 文件处理器 - 错误日志，使用UTF-8编码
        error_log_file = os.path.join(self.log_dir, f'error_{current_date}.log')
        error_handler = logging.handlers.RotatingFileHandler(
            error_log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8'  # 添加UTF-8编码
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(log_format)
        root_logger.addHandler(error_handler)
    
    @staticmethod
    def get_logger(name=None):
        """获取日志记录器实例
        
        Args:
            name: 日志记录器名称
            
        Returns:
            logging.Logger: 日志记录器实例
        """
        return logging.getLogger(name)

# 初始化全局日志配置
def init_logging():
    """初始化全局日志配置"""
    LoggerConfig()

# 导出默认日志记录器
def get_logger(name=None):
    """获取日志记录器实例
    
    Args:
        name: 日志记录器名称
        
    Returns:
        logging.Logger: 日志记录器实例
    """
    return LoggerConfig.get_logger(name)
