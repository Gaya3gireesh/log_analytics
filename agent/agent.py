import socket
import json
import time
import threading
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import yaml
import logging
from .config import ConfigManager

class LogFileHandler(FileSystemEventHandler):
    def __init__(self, tcp_client):
        self.tcp_client = tcp_client
        self.file_positions = {}
    
    def on_modified(self, event):
        if not event.is_directory and event.src_path.endswith('.log'):
            self.read_new_lines(event.src_path)
    
    def read_new_lines(self, file_path):
        try:
            with open(file_path, 'r') as f:
                # Get last position or start from end
                last_pos = self.file_positions.get(file_path, 0)
                f.seek(last_pos)
                
                for line in f:
                    log_entry = {
                        'timestamp': time.time(),
                        'source': file_path,
                        'message': line.strip(),
                        'severity': self.parse_severity(line)
                    }
                    self.tcp_client.send_log(log_entry)
                
                self.file_positions[file_path] = f.tell()
        except Exception as e:
            logging.error(f"Error reading {file_path}: {e}")
    
    def parse_severity(self, line):
        # Simple severity detection
        if 'ERROR' in line.upper():
            return 'ERROR'
        elif 'WARN' in line.upper():
            return 'WARNING'
        elif 'INFO' in line.upper():
            return 'INFO'
        return 'DEBUG'

class TCPClient:
    def __init__(self, server_host, server_port):
        self.server_host = server_host
        self.server_port = server_port
        self.socket = None
        self.connected = False
        self.reconnect_delay = 5
    
    def connect(self):
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.server_host, self.server_port))
            self.connected = True
            logging.info(f"Connected to server {self.server_host}:{self.server_port}")
        except Exception as e:
            logging.error(f"Failed to connect: {e}")
            self.connected = False
    
    def send_log(self, log_entry):
        if not self.connected:
            self.reconnect()
        
        try:
            message = json.dumps(log_entry) + '\n'
            self.socket.send(message.encode('utf-8'))
        except Exception as e:
            logging.error(f"Failed to send log: {e}")
            self.connected = False
    
    def reconnect(self):
        while not self.connected:
            logging.info("Attempting to reconnect...")
            self.connect()
            if not self.connected:
                time.sleep(self.reconnect_delay)

class LogAgent:
    def __init__(self, config_path=None):
        self.config_manager = ConfigManager(config_path)
        server_config = self.config_manager.get_server_config()
        
        self.tcp_client = TCPClient(
            server_config.host,
            server_config.port
        )
        
        self.observer = Observer()
        self.handler = LogFileHandler(self.tcp_client)
    
    def start(self):
        # Connect to server
        self.tcp_client.connect()
        
        # Start monitoring log directories
        for log_dir in self.config_manager.get_log_directories():
            self.observer.schedule(self.handler, log_dir, recursive=True)
        
        self.observer.start()
        logging.info("Agent started successfully")
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()
    
    def stop(self):
        self.observer.stop()
        self.observer.join()
        if self.tcp_client.socket:
            self.tcp_client.socket.close()
        logging.info("Agent stopped")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    agent = LogAgent('configs/agent_config.yaml')
    agent.start()