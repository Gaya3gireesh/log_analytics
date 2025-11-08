"""
Agent Module for Distributed Log Analytics System

This module provides the core agent functionality for monitoring log files
and streaming them to a central analytics server via TCP connections.

Main Components:
    - LogAgent: Main agent class for orchestrating log monitoring
    - TCPClient: Handles TCP communication with the central server
    - LogFileHandler: Monitors log files for changes using watchdog
    - ConfigManager: Manages agent configuration
    - Various utility functions for log processing and networking

Usage:
    from agent import LogAgent
    
    # Start agent with default config
    agent = LogAgent()
    agent.start()
    
    # Or with custom config
    agent = LogAgent('path/to/config.yaml')
    agent.start()
"""

__version__ = "1.0.0"
__author__ = "Log Analytics Team"
__email__ = "team@loganalytics.com"

# Import main classes for easy access
from .agent import LogAgent, TCPClient, LogFileHandler
from .config import ConfigManager, ServerConfig, LogMonitorConfig, AgentConfig
from .utils import (
    # System utilities
    get_hostname,
    get_ip_address,
    validate_connection,
    
    # File utilities
    validate_file_path,
    find_log_files,
    create_test_log_file,
    
    # Log processing utilities
    parse_log_level,
    parse_timestamp,
    format_log_entry,
    
    # Data utilities
    serialize_log_entry,
    deserialize_log_entry,
    compress_data,
    decompress_data,
    
    # Helper classes
    CircularBuffer,
    FileMonitor,
    
    # Formatting utilities
    format_bytes,
    format_duration
)

# Module-level constants
DEFAULT_SERVER_HOST = "localhost"
DEFAULT_SERVER_PORT = 9999
DEFAULT_LOG_LEVEL = "INFO"
DEFAULT_BUFFER_SIZE = 1024
DEFAULT_HEARTBEAT_INTERVAL = 60

# Supported log file patterns
SUPPORTED_LOG_PATTERNS = ["*.log", "*.txt", "*.out"]
EXCLUDED_PATTERNS = ["*.tmp", "*.backup", "*.old", "*.gz"]

# Agent status constants
AGENT_STATUS_STARTING = "starting"
AGENT_STATUS_RUNNING = "running"
AGENT_STATUS_STOPPING = "stopping"
AGENT_STATUS_STOPPED = "stopped"
AGENT_STATUS_ERROR = "error"

def create_agent(config_path=None, **kwargs):
    """
    Factory function to create a LogAgent instance with optional parameters.
    
    Args:
        config_path (str, optional): Path to configuration file
        **kwargs: Additional configuration parameters to override
        
    Returns:
        LogAgent: Configured agent instance
        
    Example:
        agent = create_agent(
            config_path='configs/agent.yaml',
            server_host='192.168.1.100',
            server_port=8888
        )
    """
    agent = LogAgent(config_path)
    
    # Override configuration with kwargs if provided
    if kwargs:
        config_manager = agent.config_manager
        
        # Server configuration overrides
        if 'server_host' in kwargs:
            config_manager.update_config('server', 'host', kwargs['server_host'])
        if 'server_port' in kwargs:
            config_manager.update_config('server', 'port', kwargs['server_port'])
        if 'server_timeout' in kwargs:
            config_manager.update_config('server', 'timeout', kwargs['server_timeout'])
            
        # Agent configuration overrides
        if 'agent_id' in kwargs:
            config_manager.update_config('agent', 'agent_id', kwargs['agent_id'])
        if 'log_level' in kwargs:
            config_manager.update_config('agent', 'log_level', kwargs['log_level'])
        if 'buffer_size' in kwargs:
            config_manager.update_config('agent', 'buffer_size', kwargs['buffer_size'])
            
        # Log monitoring overrides
        if 'log_directories' in kwargs:
            config_manager.update_config('log_monitoring', 'directories', kwargs['log_directories'])
        if 'file_patterns' in kwargs:
            config_manager.update_config('log_monitoring', 'file_patterns', kwargs['file_patterns'])
    
    return agent

def get_version():
    """Get the current version of the agent module."""
    return __version__

def get_agent_info():
    """Get information about the agent module."""
    return {
        'name': 'Log Analytics Agent',
        'version': __version__,
        'author': __author__,
        'email': __email__,
        'supported_patterns': SUPPORTED_LOG_PATTERNS,
        'excluded_patterns': EXCLUDED_PATTERNS,
        'default_config': {
            'server_host': DEFAULT_SERVER_HOST,
            'server_port': DEFAULT_SERVER_PORT,
            'log_level': DEFAULT_LOG_LEVEL,
            'buffer_size': DEFAULT_BUFFER_SIZE,
            'heartbeat_interval': DEFAULT_HEARTBEAT_INTERVAL
        }
    }

# Quick start function for development and testing
def quick_start(log_directories=None, server_host=None, server_port=None):
    """
    Quick start function for development and testing.
    
    Args:
        log_directories (list, optional): List of directories to monitor
        server_host (str, optional): Server hostname
        server_port (int, optional): Server port
        
    Returns:
        LogAgent: Running agent instance
    """
    import logging
    
    # Set up basic logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Default values for quick start
    if not log_directories:
        log_directories = ['./logs', './test_logs']
    
    if not server_host:
        server_host = DEFAULT_SERVER_HOST
        
    if not server_port:
        server_port = DEFAULT_SERVER_PORT
    
    # Create and configure agent
    agent = create_agent(
        log_directories=log_directories,
        server_host=server_host,
        server_port=server_port
    )
    
    logging.info(f"Quick starting agent with directories: {log_directories}")
    logging.info(f"Connecting to server: {server_host}:{server_port}")
    
    return agent

# Convenience imports for backward compatibility
Agent = LogAgent
Config = ConfigManager

# All public exports
__all__ = [
    # Main classes
    'LogAgent',
    'TCPClient', 
    'LogFileHandler',
    'ConfigManager',
    'ServerConfig',
    'LogMonitorConfig',
    'AgentConfig',
    
    # Utility functions
    'get_hostname',
    'get_ip_address',
    'validate_connection',
    'validate_file_path',
    'find_log_files',
    'create_test_log_file',
    'parse_log_level',
    'parse_timestamp',
    'format_log_entry',
    'serialize_log_entry',
    'deserialize_log_entry',
    'compress_data',
    'decompress_data',
    'format_bytes',
    'format_duration',
    
    # Helper classes
    'CircularBuffer',
    'FileMonitor',
    
    # Factory and convenience functions
    'create_agent',
    'quick_start',
    'get_version',
    'get_agent_info',
    
    # Constants
    'DEFAULT_SERVER_HOST',
    'DEFAULT_SERVER_PORT',
    'DEFAULT_LOG_LEVEL',
    'DEFAULT_BUFFER_SIZE',
    'DEFAULT_HEARTBEAT_INTERVAL',
    'SUPPORTED_LOG_PATTERNS',
    'EXCLUDED_PATTERNS',
    'AGENT_STATUS_STARTING',
    'AGENT_STATUS_RUNNING',
    'AGENT_STATUS_STOPPING',
    'AGENT_STATUS_STOPPED',
    'AGENT_STATUS_ERROR',
    
    # Backward compatibility
    'Agent',
    'Config'
]