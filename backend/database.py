"""
Database Layer for Network Monitoring System
Handles all database operations using SQLite
"""

import os
import sqlite3
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from contextlib import contextmanager


class DatabaseManager:
    """Manages database operations for network monitoring"""
    
    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize Database Manager
        
        Args:
            db_path: Path to SQLite database file
        """
        base_dir = os.path.dirname(os.path.abspath(__file__))
        if db_path is None:
            db_path = os.path.join(base_dir, '..', 'database', 'network_monitor.db')
        self.db_path = os.path.abspath(db_path)
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.initialize_database()
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def initialize_database(self):
        """Create database tables if they don't exist"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Devices table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS devices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    ip_address TEXT UNIQUE NOT NULL,
                    description TEXT,
                    device_type TEXT,
                    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    active INTEGER DEFAULT 1
                )
            ''')
            
            # Ping logs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS ping_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id INTEGER NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT NOT NULL,
                    response_time REAL,
                    packet_loss REAL,
                    packets_sent INTEGER,
                    packets_received INTEGER,
                    min_time REAL,
                    max_time REAL,
                    avg_time REAL,
                    error_message TEXT,
                    FOREIGN KEY (device_id) REFERENCES devices (id)
                )
            ''')
            
            # Device status table (current status)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS device_status (
                    device_id INTEGER PRIMARY KEY,
                    current_status TEXT NOT NULL,
                    last_check TIMESTAMP,
                    last_up_time TIMESTAMP,
                    last_down_time TIMESTAMP,
                    uptime_percentage REAL DEFAULT 100.0,
                    total_checks INTEGER DEFAULT 0,
                    successful_checks INTEGER DEFAULT 0,
                    FOREIGN KEY (device_id) REFERENCES devices (id)
                )
            ''')
            
            # Alerts table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id INTEGER NOT NULL,
                    alert_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    acknowledged INTEGER DEFAULT 0,
                    FOREIGN KEY (device_id) REFERENCES devices (id)
                )
            ''')
            
            # Create indexes for better query performance
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_ping_logs_device_timestamp 
                ON ping_logs(device_id, timestamp)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_alerts_device_ack 
                ON alerts(device_id, acknowledged)
            ''')
    
    # Device Management Methods
    
    def add_device(self, name: str, ip_address: str, description: str = '', 
                   device_type: str = 'Unknown') -> int:
        """
        Add a new device to monitor
        
        Args:
            name: Device name
            ip_address: IP address or hostname
            description: Device description
            device_type: Type of device (Router, Server, etc.)
            
        Returns:
            Device ID
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO devices (name, ip_address, description, device_type)
                VALUES (?, ?, ?, ?)
            ''', (name, ip_address, description, device_type))
            
            device_id = cursor.lastrowid
            
            # Initialize device status
            cursor.execute('''
                INSERT INTO device_status (device_id, current_status)
                VALUES (?, 'UNKNOWN')
            ''', (device_id,))
            
            return device_id
    
    def get_device(self, device_id: int) -> Optional[Dict]:
        """Get device information by ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM devices WHERE id = ?', (device_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_device_by_ip(self, ip_address: str) -> Optional[Dict]:
        """Get device information by IP address"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM devices WHERE ip_address = ?', (ip_address,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_all_devices(self, active_only: bool = True) -> List[Dict]:
        """Get all devices"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if active_only:
                cursor.execute('SELECT * FROM devices WHERE active = 1')
            else:
                cursor.execute('SELECT * FROM devices')
            return [dict(row) for row in cursor.fetchall()]
    
    def update_device(self, device_id: int, **kwargs) -> bool:
        """Update device information"""
        if not kwargs:
            return False
        
        allowed_fields = ['name', 'ip_address', 'description', 'device_type', 'active']
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
        
        if not updates:
            return False
        
        set_clause = ', '.join([f"{k} = ?" for k in updates.keys()])
        values = list(updates.values()) + [device_id]
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f'UPDATE devices SET {set_clause} WHERE id = ?', values)
            return cursor.rowcount > 0
    
    def delete_device(self, device_id: int) -> bool:
        """Delete a device (sets active to 0)"""
        return self.update_device(device_id, active=0)
    
    # Ping Log Methods
    
    def log_ping_result(self, device_id: int, ping_result: Dict) -> int:
        """
        Log a ping result
        
        Args:
            device_id: Device ID
            ping_result: Ping result dictionary from NetworkMonitor
            
        Returns:
            Log ID
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Insert ping log
            cursor.execute('''
                INSERT INTO ping_logs (
                    device_id, timestamp, status, response_time, packet_loss,
                    packets_sent, packets_received, min_time, max_time, avg_time,
                    error_message
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                device_id,
                ping_result.get('timestamp'),
                ping_result.get('status'),
                ping_result.get('response_time'),
                ping_result.get('packet_loss'),
                ping_result.get('packets_sent'),
                ping_result.get('packets_received'),
                ping_result.get('min_time'),
                ping_result.get('max_time'),
                ping_result.get('avg_time'),
                ping_result.get('error')
            ))
            
            log_id = cursor.lastrowid
            
            # Update device status
            self._update_device_status(cursor, device_id, ping_result)
            
            return log_id
    
    def _update_device_status(self, cursor, device_id: int, ping_result: Dict):
        """Update current device status"""
        status = ping_result.get('status')
        timestamp = ping_result.get('timestamp')
        
        # Get current status
        cursor.execute('SELECT * FROM device_status WHERE device_id = ?', (device_id,))
        current = cursor.fetchone()
        
        if current:
            total_checks = current['total_checks'] + 1
            successful_checks = current['successful_checks'] + (1 if status == 'UP' else 0)
            uptime_percentage = (successful_checks / total_checks) * 100
            
            update_fields = {
                'current_status': status,
                'last_check': timestamp,
                'total_checks': total_checks,
                'successful_checks': successful_checks,
                'uptime_percentage': uptime_percentage
            }
            
            if status == 'UP':
                update_fields['last_up_time'] = timestamp
            else:
                update_fields['last_down_time'] = timestamp
                
                # Create alert if status changed from UP to DOWN
                if current['current_status'] == 'UP':
                    self._create_alert(cursor, device_id, 'DEVICE_DOWN', 
                                     f'Device went down at {timestamp}')
            
            set_clause = ', '.join([f"{k} = ?" for k in update_fields.keys()])
            values = list(update_fields.values()) + [device_id]
            cursor.execute(f'UPDATE device_status SET {set_clause} WHERE device_id = ?', values)
    
    def _create_alert(self, cursor, device_id: int, alert_type: str, message: str):
        """Create an alert"""
        cursor.execute('''
            INSERT INTO alerts (device_id, alert_type, message)
            VALUES (?, ?, ?)
        ''', (device_id, alert_type, message))
    
    def get_device_logs(self, device_id: int, limit: int = 100) -> List[Dict]:
        """Get ping logs for a device"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM ping_logs 
                WHERE device_id = ? 
                ORDER BY timestamp DESC 
                LIMIT ?
            ''', (device_id, limit))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_device_status(self, device_id: int) -> Optional[Dict]:
        """Get current device status"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM device_status WHERE device_id = ?', (device_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_all_device_status(self) -> List[Dict]:
        """Get status for all devices"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT d.*, ds.* 
                FROM devices d
                LEFT JOIN device_status ds ON d.id = ds.device_id
                WHERE d.active = 1
            ''')
            return [dict(row) for row in cursor.fetchall()]
    
    # Alert Methods
    
    def get_unacknowledged_alerts(self, device_id: Optional[int] = None) -> List[Dict]:
        """Get unacknowledged alerts"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if device_id:
                cursor.execute('''
                    SELECT a.*, d.name as device_name, d.ip_address 
                    FROM alerts a
                    JOIN devices d ON a.device_id = d.id
                    WHERE a.acknowledged = 0 AND a.device_id = ?
                    ORDER BY a.timestamp DESC
                ''', (device_id,))
            else:
                cursor.execute('''
                    SELECT a.*, d.name as device_name, d.ip_address 
                    FROM alerts a
                    JOIN devices d ON a.device_id = d.id
                    WHERE a.acknowledged = 0
                    ORDER BY a.timestamp DESC
                ''')
            return [dict(row) for row in cursor.fetchall()]
    
    def acknowledge_alert(self, alert_id: int) -> bool:
        """Acknowledge an alert"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('UPDATE alerts SET acknowledged = 1 WHERE id = ?', (alert_id,))
            return cursor.rowcount > 0
    
    # Statistics Methods
    
    def get_device_statistics(self, device_id: int, hours: int = 24) -> Dict:
        """Get statistics for a device over a time period"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            since = (datetime.now() - timedelta(hours=hours)).isoformat()
            
            cursor.execute('''
                SELECT 
                    COUNT(*) as total_pings,
                    SUM(CASE WHEN status = 'UP' THEN 1 ELSE 0 END) as successful_pings,
                    AVG(response_time) as avg_response_time,
                    MIN(response_time) as min_response_time,
                    MAX(response_time) as max_response_time,
                    AVG(packet_loss) as avg_packet_loss
                FROM ping_logs
                WHERE device_id = ? AND timestamp >= ?
            ''', (device_id, since))
            
            row = cursor.fetchone()
            stats = dict(row) if row else {}
            
            if stats.get('total_pings', 0) > 0:
                stats['uptime_percentage'] = (stats['successful_pings'] / stats['total_pings']) * 100
            else:
                stats['uptime_percentage'] = 0
            
            return stats


# Example usage
if __name__ == "__main__":
    db = DatabaseManager('../database/network_monitor.db')
    
    # Add sample devices
    print("Adding sample devices...")
    device1_id = db.add_device("Google DNS", "8.8.8.8", "Google Public DNS Server", "DNS Server")
    device2_id = db.add_device("Cloudflare DNS", "1.1.1.1", "Cloudflare Public DNS", "DNS Server")
    
    print(f"Added devices: {device1_id}, {device2_id}")
    
    # Get all devices
    devices = db.get_all_devices()
    print(f"\nTotal devices: {len(devices)}")
    for device in devices:
        print(f"  - {device['name']} ({device['ip_address']})")
