# 系统配置管理
import json
from typing import Dict, Any, Optional, List, Type
import os
import re
import datetime

class Config:
    """增强版配置管理类，用于加载和管理系统配置"""
    
    # 默认配置
    DEFAULT_CONFIG = {
        "version": "1.0.0",
        "system": {
            "name": "深海RAG系统",
            "debug": False,
            "log_level": "INFO"
        },
        "data_pipeline": {
            "pdf_parser": {
                "engine": "nougat",
                "resolution": 300
            },
            "chunking": {
                "max_chunk_size": 1000,
                "overlap": 100,
                "strategy": "markdown_title"
            }
        },
        "retrieval": {
            "hybrid": {
                "use_rrf": True,
                "top_k": 5
            },
            "sparse": {
                "top_k": 10
            },
            "dense": {
                "top_k": 10,
                "similarity_threshold": 0.5
            }
        },
        "llm": {
            "type": "ollama",
            "model": "gpt-3.5-turbo",
            "temperature": 0.3,
            "max_tokens": 2048
        },
        "ui": {
            "web": {
                "host": "0.0.0.0",
                "port": 5000,
                "debug": False
            }
        }
    }
    
    def __init__(self, config_path: str = "config.json", use_defaults: bool = True):
        """初始化配置管理
        
        Args:
            config_path: 配置文件路径
            use_defaults: 是否使用默认配置作为基础
        """
        self.config_path = config_path
        self.use_defaults = use_defaults
        self._config = self.DEFAULT_CONFIG.copy() if use_defaults else {}
        self._load_config()
        self._load_environment_variables()
    
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件，支持默认配置
        
        Returns:
            配置字典
        """
        if not os.path.exists(self.config_path):
            print(f"⚠️  配置文件不存在: {self.config_path}，使用默认配置")
            return self._config
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                loaded_config = json.load(f)
            
            # 合并配置，优先级：加载的配置 > 默认配置
            self._merge_configs(self._config, loaded_config)
            print(f"✅ 配置文件加载成功: {self.config_path}")
        except json.JSONDecodeError as e:
            print(f"❌ 配置文件格式错误: {self.config_path}，错误: {e}")
        except Exception as e:
            print(f"❌ 加载配置文件失败: {self.config_path}，错误: {e}")
        
        return self._config
    
    def _merge_configs(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """合并配置字典
        
        Args:
            base: 基础配置
            override: 覆盖配置
        
        Returns:
            合并后的配置
        """
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                # 递归合并字典
                self._merge_configs(base[key], value)
            else:
                # 覆盖或添加配置项
                base[key] = value
        return base
    
    def _load_environment_variables(self):
        """从环境变量加载配置，覆盖文件配置
        环境变量格式: DEEP_OCEAN_{SECTION}_{KEY}=value
        例如: DEEP_OCEAN_LLM_MODEL=gpt-4
        """
        prefix = "DEEP_OCEAN_"
        for env_key, env_value in os.environ.items():
            if env_key.startswith(prefix):
                # 转换环境变量名称为配置键
                config_key = env_key[len(prefix):].lower()
                # 将下划线转换为点分隔符
                config_key = config_key.replace('_', '.')
                
                # 尝试解析值的类型
                parsed_value = self._parse_env_value(env_value)
                
                # 设置配置值
                self.set(config_key, parsed_value)
                print(f"📝 从环境变量加载配置: {config_key} = {parsed_value}")
    
    def _parse_env_value(self, value: str) -> Any:
        """解析环境变量值，转换为适当的类型
        
        Args:
            value: 环境变量字符串值
            
        Returns:
            解析后的类型值
        """
        # 尝试解析为布尔值
        if value.lower() == "true":
            return True
        if value.lower() == "false":
            return False
        
        # 尝试解析为整数
        try:
            return int(value)
        except ValueError:
            pass
        
        # 尝试解析为浮点数
        try:
            return float(value)
        except ValueError:
            pass
        
        # 尝试解析为JSON
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            pass
        
        # 否则返回字符串
        return value
    
    def get(self, key: str, default: Any = None, value_type: Type = None) -> Any:
        """获取配置值，支持点分隔符访问和类型转换
        
        Args:
            key: 配置键，支持点分隔符（如 "system.version"）
            default: 默认值
            value_type: 期望的返回值类型，自动转换
        
        Returns:
            配置值
        """
        keys = key.split('.')
        value = self._config
        
        try:
            for k in keys:
                value = value[k]
            
            # 类型转换
            if value_type is not None:
                return self._convert_type(value, value_type, default)
            
            return value
        except (KeyError, TypeError):
            return default
    
    def _convert_type(self, value: Any, target_type: Type, default: Any = None) -> Any:
        """将值转换为目标类型
        
        Args:
            value: 原始值
            target_type: 目标类型
            default: 转换失败时的默认值
            
        Returns:
            转换后的值或默认值
        """
        try:
            if target_type == bool:
                return bool(value)
            elif target_type == int:
                return int(value)
            elif target_type == float:
                return float(value)
            elif target_type == list:
                return list(value)
            elif target_type == dict:
                return dict(value)
            elif target_type == str:
                return str(value)
            else:
                return value
        except (ValueError, TypeError):
            return default
    
    def get_int(self, key: str, default: int = 0) -> int:
        """获取整数类型的配置值
        
        Args:
            key: 配置键
            default: 默认值
            
        Returns:
            整数配置值
        """
        return self.get(key, default, int)
    
    def get_float(self, key: str, default: float = 0.0) -> float:
        """获取浮点数类型的配置值
        
        Args:
            key: 配置键
            default: 默认值
            
        Returns:
            浮点数配置值
        """
        return self.get(key, default, float)
    
    def get_bool(self, key: str, default: bool = False) -> bool:
        """获取布尔类型的配置值
        
        Args:
            key: 配置键
            default: 默认值
            
        Returns:
            布尔配置值
        """
        return self.get(key, default, bool)
    
    def get_list(self, key: str, default: list = None) -> list:
        """获取列表类型的配置值
        
        Args:
            key: 配置键
            default: 默认值
            
        Returns:
            列表配置值
        """
        if default is None:
            default = []
        return self.get(key, default, list)
    
    def get_dict(self, key: str, default: dict = None) -> dict:
        """获取字典类型的配置值
        
        Args:
            key: 配置键
            default: 默认值
            
        Returns:
            字典配置值
        """
        if default is None:
            default = {}
        return self.get(key, default, dict)
    
    def set(self, key: str, value: Any):
        """设置配置值，支持点分隔符访问
        
        Args:
            key: 配置键，支持点分隔符
            value: 配置值
        """
        keys = key.split('.')
        config = self._config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
    
    def save(self, path: Optional[str] = None, indent: int = 2):
        """保存配置到文件
        
        Args:
            path: 保存路径，默认使用初始化时的路径
            indent: JSON缩进空格数
        """
        save_path = path or self.config_path
        
        try:
            with open(save_path, 'w', encoding='utf-8') as f:
                json.dump(self._config, f, ensure_ascii=False, indent=indent)
            print(f"✅ 配置文件保存成功: {save_path}")
        except Exception as e:
            print(f"❌ 保存配置文件失败: {save_path}，错误: {e}")
    
    def reload(self):
        """重新加载配置文件"""
        print("🔄 重新加载配置文件...")
        # 重置配置到默认状态
        self._config = self.DEFAULT_CONFIG.copy() if self.use_defaults else {}
        # 重新加载配置文件
        self._load_config()
        # 重新加载环境变量
        self._load_environment_variables()
    
    def get_config_path(self) -> str:
        """获取配置文件路径
        
        Returns:
            配置文件路径
        """
        return self.config_path
    
    def get_config_summary(self) -> Dict[str, Any]:
        """获取配置摘要
        
        Returns:
            配置摘要字典
        """
        summary = {
            "version": self.get("version"),
            "system": {
                "name": self.get("system.name"),
                "debug": self.get_bool("system.debug"),
                "log_level": self.get("system.log_level")
            },
            "data_pipeline": {
                "pdf_parser_engine": self.get("data_pipeline.pdf_parser.engine"),
                "max_chunk_size": self.get_int("data_pipeline.chunking.max_chunk_size")
            },
            "retrieval": {
                "use_rrf": self.get_bool("retrieval.hybrid.use_rrf"),
                "top_k": self.get_int("retrieval.hybrid.top_k")
            },
            "llm": {
                "type": self.get("llm.type"),
                "model": self.get("llm.model")
            },
            "ui": {
                "web_host": self.get("ui.web.host"),
                "web_port": self.get_int("ui.web.port")
            }
        }
        return summary
    
    def list_config_keys(self, prefix: str = "", separator: str = ".") -> List[str]:
        """列出所有配置键
        
        Args:
            prefix: 配置键前缀
            separator: 分隔符
            
        Returns:
            配置键列表
        """
        keys = []
        config = self._config
        
        # 如果有前缀，先获取前缀对应的配置
        if prefix:
            try:
                for k in prefix.split(separator):
                    config = config[k]
            except (KeyError, TypeError):
                return keys
        
        def _list_keys(config_part, current_path):
            """递归列出配置键"""
            for key, value in config_part.items():
                new_path = f"{current_path}{separator}{key}" if current_path else key
                if isinstance(value, dict):
                    _list_keys(value, new_path)
                else:
                    keys.append(new_path)
        
        _list_keys(config, prefix)
        return keys
    
    def validate_config(self) -> Dict[str, Any]:
        """验证配置的有效性
        
        Returns:
            验证结果，包含有效和无效的配置项
        """
        validation = {
            "valid": [],
            "invalid": []
        }
        
        # 验证基本配置项
        required_keys = [
            "version",
            "system.debug",
            "data_pipeline.chunking.max_chunk_size",
            "retrieval.hybrid.top_k",
            "llm.type",
            "llm.model"
        ]
        
        for key in required_keys:
            value = self.get(key)
            if value is not None:
                validation["valid"].append(key)
            else:
                validation["invalid"].append(key)
        
        # 验证特定配置项的值范围
        numeric_configs = [
            ("data_pipeline.chunking.max_chunk_size", 100, 5000),
            ("data_pipeline.chunking.overlap", 0, 500),
            ("retrieval.hybrid.top_k", 1, 20),
            ("llm.temperature", 0.0, 1.0),
            ("llm.max_tokens", 100, 8192)
        ]
        
        for key, min_val, max_val in numeric_configs:
            value = self.get_float(key)
            if value is not None:
                if min_val <= value <= max_val:
                    validation["valid"].append(key)
                else:
                    validation["invalid"].append(f"{key} (范围: {min_val}-{max_val})")
        
        return validation
    
    def get_current_timestamp(self) -> str:
        """获取当前时间戳，用于配置文件的版本控制
        
        Returns:
            当前时间戳字符串
        """
        return datetime.datetime.now().isoformat()
    
    def __getitem__(self, key: str) -> Any:
        """支持 [] 操作符访问配置
        
        Args:
            key: 配置键
        
        Returns:
            配置值
        """
        return self.get(key)
    
    def __setitem__(self, key: str, value: Any):
        """支持 [] 操作符设置配置
        
        Args:
            key: 配置键
            value: 配置值
        """
        self.set(key, value)
    
    def __contains__(self, key: str) -> bool:
        """支持 in 操作符检查配置键是否存在
        
        Args:
            key: 配置键
        
        Returns:
            是否存在
        """
        value = self.get(key, None)
        return value is not None
    
    def __str__(self) -> str:
        """返回配置的字符串表示
        
        Returns:
            配置的字符串表示
        """
        return json.dumps(self._config, ensure_ascii=False, indent=2)
    
    def __repr__(self) -> str:
        """返回配置的调试字符串表示
        
        Returns:
            配置的调试字符串表示
        """
        return f"Config(config_path={self.config_path}, use_defaults={self.use_defaults})"
