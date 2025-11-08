import os
import re
import time
import hashlib
import fnmatch
import gzip
import json
import socket
from typing import List, Dict, Optional, Tuple, Any, Generator
from datetime import datetime, timezone
import logging

def get_hostname() -> str:
    """Get the current hostname"""
    try:
        return socket.gethostname()
    except Exception:
        return "unknown_host"

def get_ip_address() -> str:
    """Get the local IP address"""
    try:
        # Connect to a remote address to determine local IP
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"

def validate_file_path(file_path: str) -> bool:
    """Validate if a file path is accessible and readable"""
    try:
        return os.path.isfile(file_path) and os.access(file_path, os.R_OK)
    except Exception:
        return False

def get_file_size(file_path: str) -> int:
    """Get file size in bytes"""
    try:
        return os.path.getsize(file_path)
    except (OSError, FileNotFoundError):
        return 0

def get_file_modification_time(file_path: str) -> float:
    """Get file modification time as timestamp"""
    try:
        return os.path.getmtime(file_path)
    except (OSError, FileNotFoundError):
        return 0.0

def calculate_file_hash(file_path: str, chunk_size: int = 8192) -> str:
    """Calculate MD5 hash of a file"""
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(chunk_size), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except Exception as e:
        logging.error(f"Error calculating hash for {file_path}: {e}")
        return ""

def match_file_patterns(file_path: str, patterns: List[str]) -> bool:
    """Check if file matches any of the given patterns"""
    filename = os.path.basename(file_path)
    return any(fnmatch.fnmatch(filename, pattern) for pattern in patterns)

def is_file_excluded(file_path: str, exclude_patterns: List[str]) -> bool:
    """Check if file should be excluded based on patterns"""
    return match_file_patterns(file_path, exclude_patterns)

def find_log_files(directory: str, include_patterns: List[str], 
                   exclude_patterns: List[str] = None) -> List[str]:
    """Find all log files in a directory matching the patterns"""
    exclude_patterns = exclude_patterns or []
    log_files = []
    
    try:
        for root, dirs, files in os.walk(directory):
            for file in files:
                file_path = os.path.join(root, file)
                
                # Check if file matches include patterns
                if match_file_patterns(file_path, include_patterns):
                    # Check if file should be excluded
                    if not is_file_excluded(file_path, exclude_patterns):
                        if validate_file_path(file_path):
                            log_files.append(file_path)
    except Exception as e:
        logging.error(f"Error scanning directory {directory}: {e}")
    
    return log_files

def parse_log_level(line: str) -> str:
    """Extract log level from a log line"""
    # Common log level patterns
    level_patterns = [
        r'\b(TRACE|DEBUG|INFO|WARN|WARNING|ERROR|FATAL|CRITICAL)\b',
        r'\[(TRACE|DEBUG|INFO|WARN|WARNING|ERROR|FATAL|CRITICAL)\]',
        r'<(TRACE|DEBUG|INFO|WARN|WARNING|ERROR|FATAL|CRITICAL)>',
    ]
    
    line_upper = line.upper()
    for pattern in level_patterns:
        match = re.search(pattern, line_upper)
        if match:
            level = match.group(1)
            # Normalize level names
            if level == "WARN":
                return "WARNING"
            elif level == "FATAL":
                return "CRITICAL"
            return level
    
    return "INFO"  # Default level

def parse_timestamp(line: str) -> Optional[float]:
    """Extract timestamp from a log line"""
    # Common timestamp patterns
    timestamp_patterns = [
        # ISO 8601: 2023-12-07T10:30:45.123Z
        r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z?)',
        # Standard format: 2023-12-07 10:30:45
        r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})',
        # Log format: [2023-12-07 10:30:45]
        r'\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]',
        # Unix timestamp: 1701942645
        r'\b(\d{10})\b',
    ]
    
    for pattern in timestamp_patterns:
        match = re.search(pattern, line)
        if match:
            timestamp_str = match.group(1)
            try:
                # Try parsing as Unix timestamp
                if timestamp_str.isdigit() and len(timestamp_str) == 10:
                    return float(timestamp_str)
                
                # Try parsing as datetime
                for fmt in ['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ', 
                           '%Y-%m-%d %H:%M:%S']:
                    try:
                        dt = datetime.strptime(timestamp_str, fmt)
                        return dt.replace(tzinfo=timezone.utc).timestamp()
                    except ValueError:
                        continue
            except Exception:
                continue
    
    return None

def format_log_entry(message: str, source: str, agent_id: str = None) -> Dict[str, Any]:
    """Format a log entry into standardized structure"""
    timestamp = time.time()
    parsed_timestamp = parse_timestamp(message)
    
    entry = {
        'timestamp': parsed_timestamp or timestamp,
        'received_timestamp': timestamp,
        'source': source,
        'hostname': get_hostname(),
        'agent_id': agent_id or get_hostname(),
        'message': message.strip(),
        'severity': parse_log_level(message),
        'size': len(message)
    }
    
    # Add file metadata if available
    if os.path.exists(source):
        entry['file_size'] = get_file_size(source)
        entry['file_modified'] = get_file_modification_time(source)
    
    return entry

def compress_data(data: str) -> bytes:
    """Compress string data using gzip"""
    try:
        return gzip.compress(data.encode('utf-8'))
    except Exception as e:
        logging.error(f"Error compressing data: {e}")
        return data.encode('utf-8')

def decompress_data(data: bytes) -> str:
    """Decompress gzip data to string"""
    try:
        return gzip.decompress(data).decode('utf-8')
    except Exception as e:
        logging.error(f"Error decompressing data: {e}")
        return data.decode('utf-8', errors='ignore')

def serialize_log_entry(entry: Dict[str, Any], compress: bool = False) -> bytes:
    """Serialize log entry to bytes for transmission"""
    try:
        json_str = json.dumps(entry, separators=(',', ':'))
        if compress:
            return compress_data(json_str)
        return json_str.encode('utf-8')
    except Exception as e:
        logging.error(f"Error serializing log entry: {e}")
        return b''

def deserialize_log_entry(data: bytes, compressed: bool = False) -> Optional[Dict[str, Any]]:
    """Deserialize bytes to log entry dictionary"""
    try:
        if compressed:
            json_str = decompress_data(data)
        else:
            json_str = data.decode('utf-8')
        
        return json.loads(json_str)
    except Exception as e:
        logging.error(f"Error deserializing log entry: {e}")
        return None

def create_heartbeat_message(agent_id: str, status: str = "alive") -> Dict[str, Any]:
    """Create a heartbeat message"""
    return {
        'type': 'heartbeat',
        'agent_id': agent_id,
        'hostname': get_hostname(),
        'ip_address': get_ip_address(),
        'timestamp': time.time(),
        'status': status,
        'version': '1.0'
    }

def validate_connection(host: str, port: int, timeout: int = 5) -> bool:
    """Test if a TCP connection can be established"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            return result == 0
    except Exception:
        return False

def retry_operation(func, max_retries: int = 3, delay: float = 1.0, 
                   backoff_factor: float = 2.0) -> Any:
    """Retry an operation with exponential backoff"""
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            
            wait_time = delay * (backoff_factor ** attempt)
            logging.warning(f"Operation failed (attempt {attempt + 1}/{max_retries}): {e}")
            logging.info(f"Retrying in {wait_time:.1f} seconds...")
            time.sleep(wait_time)

def safe_read_file_lines(file_path: str, start_pos: int = 0, 
                        encoding: str = 'utf-8') -> Generator[Tuple[str, int], None, None]:
    """Safely read file lines starting from a position"""
    try:
        with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
            f.seek(start_pos)
            while True:
                line = f.readline()
                if not line:
                    break
                yield line.rstrip('\n\r'), f.tell()
    except Exception as e:
        logging.error(f"Error reading file {file_path}: {e}")

def ensure_directory_exists(directory: str) -> bool:
    """Ensure a directory exists, create if necessary"""
    try:
        os.makedirs(directory, exist_ok=True)
        return True
    except Exception as e:
        logging.error(f"Failed to create directory {directory}: {e}")
        return False

def is_text_file(file_path: str, sample_size: int = 1024) -> bool:
    """Check if a file is likely to be a text file"""
    try:
        with open(file_path, 'rb') as f:
            sample = f.read(sample_size)
            if not sample:
                return True  # Empty file is considered text
            
            # Check for null bytes (binary indicator)
            if b'\x00' in sample:
                return False
            
            # Check if we can decode as UTF-8
            try:
                sample.decode('utf-8')
                return True
            except UnicodeDecodeError:
                # Try other common encodings
                for encoding in ['latin-1', 'cp1252']:
                    try:
                        sample.decode(encoding)
                        return True
                    except UnicodeDecodeError:
                        continue
                return False
    except Exception:
        return False

def format_bytes(bytes_size: int) -> str:
    """Format bytes size in human readable format"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.1f}{unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.1f}PB"

def format_duration(seconds: float) -> str:
    """Format duration in human readable format"""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        return f"{seconds/60:.1f}m"
    elif seconds < 86400:
        return f"{seconds/3600:.1f}h"
    else:
        return f"{seconds/86400:.1f}d"

class CircularBuffer:
    """A simple circular buffer for storing recent log entries"""
    
    def __init__(self, max_size: int = 1000):
        self.max_size = max_size
        self.buffer = []
        self.index = 0
        self.is_full = False
    
    def add(self, item: Any):
        """Add an item to the buffer"""
        if len(self.buffer) < self.max_size:
            self.buffer.append(item)
        else:
            self.buffer[self.index] = item
            self.index = (self.index + 1) % self.max_size
            self.is_full = True
    
    def get_recent(self, count: int = None) -> List[Any]:
        """Get recent items from the buffer"""
        if not count:
            count = len(self.buffer)
        
        if not self.is_full:
            return self.buffer[-count:]
        
        # Buffer is full, need to handle circular nature
        if count >= self.max_size:
            # Return all items in correct order
            return self.buffer[self.index:] + self.buffer[:self.index]
        
        # Return last 'count' items
        start_idx = (self.index - count) % self.max_size
        if start_idx < self.index:
            return self.buffer[start_idx:self.index]
        else:
            return self.buffer[start_idx:] + self.buffer[:self.index]
    
    def clear(self):
        """Clear the buffer"""
        self.buffer.clear()
        self.index = 0
        self.is_full = False
    
    def size(self) -> int:
        """Get current buffer size"""
        return len(self.buffer)

class FileMonitor:
    """Monitor file position and rotation state"""
    
    def __init__(self):
        self.file_positions = {}
        self.file_inodes = {}
    
    def get_position(self, file_path: str) -> int:
        """Get current position for a file"""
        return self.file_positions.get(file_path, 0)
    
    def set_position(self, file_path: str, position: int):
        """Set position for a file"""
        self.file_positions[file_path] = position
        # Also track inode for rotation detection
        try:
            stat = os.stat(file_path)
            self.file_inodes[file_path] = stat.st_ino
        except OSError:
            pass
    
    def check_rotation(self, file_path: str) -> bool:
        """Check if file has been rotated"""
        if file_path not in self.file_inodes:
            return False
        
        try:
            stat = os.stat(file_path)
            current_inode = stat.st_ino
            stored_inode = self.file_inodes[file_path]
            
            if current_inode != stored_inode:
                # File rotated, reset position
                self.file_positions[file_path] = 0
                self.file_inodes[file_path] = current_inode
                return True
        except OSError:
            # File might be temporarily unavailable
            pass
        
        return False

def create_test_log_file(file_path: str, num_entries: int = 100):
    """Create a test log file for testing purposes"""
    ensure_directory_exists(os.path.dirname(file_path))
    
    log_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR']
    messages = [
        'User login successful',
        'Database connection established',
        'Request processed successfully',
        'Cache miss for key',
        'Memory usage: 85%',
        'Failed to connect to external service',
        'Invalid input received',
        'System backup completed'
    ]
    
    with open(file_path, 'w') as f:
        for i in range(num_entries):
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            level = log_levels[i % len(log_levels)]
            message = messages[i % len(messages)]
            
            log_line = f"[{timestamp}] {level}: {message} (entry {i+1})\n"
            f.write(log_line)
            
            # Add some variety
            if i % 10 == 0:
                f.write(f"[{timestamp}] INFO: Checkpoint reached at entry {i+1}\n")
    
    logging.info(f"Test log file created: {file_path} with {num_entries} entries")