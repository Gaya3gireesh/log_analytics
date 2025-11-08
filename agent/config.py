import os
import yaml
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass, field

@dataclass
class ServerConfig:
    """Server connection configuration"""
    host: str = "localhost"
    port: int = 9999
    timeout: int = 30
    max_retries: int = 5
    retry_delay: int = 5

@dataclass
class LogMonitorConfig:
    """Log monitoring configuration"""
    directories: List[str] = field(default_factory=list)
    file_patterns: List[str] = field(default_factory=lambda: ["*.log", "*.txt"])
    exclude_patterns: List[str] = field(default_factory=lambda: ["*.tmp", "*.backup"])
    max_file_size_mb: int = 100
    encoding: str = "utf-8"
    poll_interval: float = 1.0

@dataclass
class AgentConfig:
    """Main agent configuration"""
    agent_id: str = "default_agent"
    log_level: str = "INFO"
    buffer_size: int = 1024
    heartbeat_interval: int = 60
    enable_compression: bool = False
    
class ConfigManager:
    """Manages agent configuration loading and validation"""
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or self._get_default_config_path()
        self.server_config = ServerConfig()
        self.log_monitor_config = LogMonitorConfig()
        self.agent_config = AgentConfig()
        
        self._load_config()
        self._validate_config()
    
    def _get_default_config_path(self) -> str:
        """Get default configuration file path"""
        # Look for config file in configs directory
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(current_dir)
        config_path = os.path.join(project_root, "configs", "agent_config.yaml")
        
        if not os.path.exists(config_path):
            # Fall back to local config file
            config_path = os.path.join(current_dir, "agent_config.yaml")
        
        return config_path
    
    def _load_config(self):
        """Load configuration from YAML file"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config_data = yaml.safe_load(f)
                
                if config_data:
                    self._parse_config(config_data)
                    logging.info(f"Configuration loaded from {self.config_path}")
            else:
                logging.warning(f"Config file not found: {self.config_path}. Using defaults.")
                self._create_default_config()
        
        except Exception as e:
            logging.error(f"Error loading config: {e}")
            logging.info("Using default configuration")
    
    def _parse_config(self, config_data: Dict):
        """Parse configuration data into dataclass objects"""
        
        # Parse server configuration
        if 'server' in config_data:
            server_data = config_data['server']
            self.server_config = ServerConfig(
                host=server_data.get('host', self.server_config.host),
                port=server_data.get('port', self.server_config.port),
                timeout=server_data.get('timeout', self.server_config.timeout),
                max_retries=server_data.get('max_retries', self.server_config.max_retries),
                retry_delay=server_data.get('retry_delay', self.server_config.retry_delay)
            )
        
        # Parse log monitoring configuration
        if 'log_monitoring' in config_data:
            log_data = config_data['log_monitoring']
            self.log_monitor_config = LogMonitorConfig(
                directories=log_data.get('directories', self.log_monitor_config.directories),
                file_patterns=log_data.get('file_patterns', self.log_monitor_config.file_patterns),
                exclude_patterns=log_data.get('exclude_patterns', self.log_monitor_config.exclude_patterns),
                max_file_size_mb=log_data.get('max_file_size_mb', self.log_monitor_config.max_file_size_mb),
                encoding=log_data.get('encoding', self.log_monitor_config.encoding),
                poll_interval=log_data.get('poll_interval', self.log_monitor_config.poll_interval)
            )
        
        # Parse agent configuration
        if 'agent' in config_data:
            agent_data = config_data['agent']
            self.agent_config = AgentConfig(
                agent_id=agent_data.get('agent_id', self.agent_config.agent_id),
                log_level=agent_data.get('log_level', self.agent_config.log_level),
                buffer_size=agent_data.get('buffer_size', self.agent_config.buffer_size),
                heartbeat_interval=agent_data.get('heartbeat_interval', self.agent_config.heartbeat_interval),
                enable_compression=agent_data.get('enable_compression', self.agent_config.enable_compression)
            )
    
    def _validate_config(self):
        """Validate configuration parameters"""
        errors = []
        
        # Validate server config
        if not isinstance(self.server_config.port, int) or not (1 <= self.server_config.port <= 65535):
            errors.append("Server port must be an integer between 1 and 65535")
        
        if not self.server_config.host:
            errors.append("Server host cannot be empty")
        
        # Validate log monitoring config
        if not self.log_monitor_config.directories:
            logging.warning("No log directories specified. Agent will not monitor any files.")
        
        for directory in self.log_monitor_config.directories:
            if not os.path.exists(directory):
                logging.warning(f"Log directory does not exist: {directory}")
        
        # Validate agent config
        if not self.agent_config.agent_id:
            errors.append("Agent ID cannot be empty")
        
        if self.agent_config.log_level not in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            errors.append("Invalid log level. Must be DEBUG, INFO, WARNING, ERROR, or CRITICAL")
        
        if errors:
            raise ValueError(f"Configuration validation failed: {'; '.join(errors)}")
    
    def _create_default_config(self):
        """Create a default configuration file"""
        default_config = {
            'server': {
                'host': self.server_config.host,
                'port': self.server_config.port,
                'timeout': self.server_config.timeout,
                'max_retries': self.server_config.max_retries,
                'retry_delay': self.server_config.retry_delay
            },
            'log_monitoring': {
                'directories': ["./logs", "/var/log"],
                'file_patterns': self.log_monitor_config.file_patterns,
                'exclude_patterns': self.log_monitor_config.exclude_patterns,
                'max_file_size_mb': self.log_monitor_config.max_file_size_mb,
                'encoding': self.log_monitor_config.encoding,
                'poll_interval': self.log_monitor_config.poll_interval
            },
            'agent': {
                'agent_id': 'agent_001',
                'log_level': self.agent_config.log_level,
                'buffer_size': self.agent_config.buffer_size,
                'heartbeat_interval': self.agent_config.heartbeat_interval,
                'enable_compression': self.agent_config.enable_compression
            }
        }
        
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(default_config, f, default_flow_style=False, indent=2)
            logging.info(f"Default configuration created at {self.config_path}")
        except Exception as e:
            logging.error(f"Failed to create default config: {e}")
    
    def reload_config(self):
        """Reload configuration from file"""
        self._load_config()
        self._validate_config()
        logging.info("Configuration reloaded")
    
    def get_server_config(self) -> ServerConfig:
        """Get server configuration"""
        return self.server_config
    
    def get_log_monitor_config(self) -> LogMonitorConfig:
        """Get log monitoring configuration"""
        return self.log_monitor_config
    
    def get_agent_config(self) -> AgentConfig:
        """Get agent configuration"""
        return self.agent_config
    
    def get_log_directories(self) -> List[str]:
        """Get log directories to monitor"""
        return self.log_monitor_config.directories
    
    def update_config(self, section: str, key: str, value):
        """Update a specific configuration value"""
        if section == 'server':
            setattr(self.server_config, key, value)
        elif section == 'log_monitoring':
            setattr(self.log_monitor_config, key, value)
        elif section == 'agent':
            setattr(self.agent_config, key, value)
        else:
            raise ValueError(f"Unknown configuration section: {section}")
        
        self._validate_config()
        logging.info(f"Configuration updated: {section}.{key} = {value}")

# Convenience functions for easy access
def load_config(config_path: Optional[str] = None) -> ConfigManager:
    """Load configuration and return ConfigManager instance"""
    return ConfigManager(config_path)

def get_default_config() -> Dict:
    """Get default configuration as dictionary"""
    return {
        'server': {
            'host': 'localhost',
            'port': 9999,
            'timeout': 30,
            'max_retries': 5,
            'retry_delay': 5
        },
        'log_monitoring': {
            'directories': ['./logs', '/var/log'],
            'file_patterns': ['*.log', '*.txt'],
            'exclude_patterns': ['*.tmp', '*.backup'],
            'max_file_size_mb': 100,
            'encoding': 'utf-8',
            'poll_interval': 1.0
        },
        'agent': {
            'agent_id': 'agent_001',
            'log_level': 'INFO',
            'buffer_size': 1024,
            'heartbeat_interval': 60,
            'enable_compression': False
        }
    }