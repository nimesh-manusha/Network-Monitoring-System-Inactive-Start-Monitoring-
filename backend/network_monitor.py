"""
Network Monitoring Core Module
Handles ICMP ping operations, response time calculation, and packet loss detection
"""

import platform
import subprocess
import re
import time
from typing import Dict, Optional
from datetime import datetime


class NetworkMonitor:
    """Core class for monitoring network devices"""
    
    def __init__(self, timeout: int = 2, packet_count: int = 4):
        """
        Initialize NetworkMonitor
        
        Args:
            timeout: Ping timeout in seconds
            packet_count: Number of ping packets to send
        """
        self.timeout = timeout
        self.packet_count = packet_count
        self.platform = platform.system().lower()
    
    def ping_device(self, ip_address: str) -> Dict:
        """
        Ping a device and collect statistics
        
        Args:
            ip_address: IP address or hostname to ping
            
        Returns:
            Dictionary containing ping results
        """
        result = {
            'ip_address': ip_address,
            'timestamp': datetime.now().isoformat(),
            'status': 'DOWN',
            'response_time': None,
            'packet_loss': 100.0,
            'packets_sent': self.packet_count,
            'packets_received': 0,
            'min_time': None,
            'max_time': None,
            'avg_time': None
        }
        
        try:
            # Build ping command based on platform
            if self.platform == 'windows':
                command = [
                    'ping',
                    '-n', str(self.packet_count),
                    '-w', str(self.timeout * 1000),  # Windows uses milliseconds
                    ip_address
                ]
            else:  # Linux/Mac
                command = [
                    'ping',
                    '-c', str(self.packet_count),
                    '-W', str(self.timeout),
                    ip_address
                ]
            
            # Execute ping command
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            stdout, stderr = process.communicate(timeout=self.timeout * self.packet_count + 5)
            
            # Parse ping output
            if process.returncode == 0:
                result['status'] = 'UP'
                self._parse_ping_output(stdout, result)
            else:
                # Try to extract partial information even on failure
                self._parse_ping_output(stdout, result)
                
        except subprocess.TimeoutExpired:
            result['status'] = 'TIMEOUT'
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _parse_ping_output(self, output: str, result: Dict) -> None:
        """
        Parse ping command output to extract statistics
        
        Args:
            output: Ping command output
            result: Result dictionary to update
        """
        if self.platform == 'windows':
            self._parse_windows_ping(output, result)
        else:
            self._parse_unix_ping(output, result)
    
    def _parse_windows_ping(self, output: str, result: Dict) -> None:
        """Parse Windows ping output"""
        # Extract response times
        time_pattern = r'time[<=](\d+)ms'
        times = [int(t) for t in re.findall(time_pattern, output)]
        
        if times:
            result['min_time'] = min(times)
            result['max_time'] = max(times)
            result['avg_time'] = sum(times) / len(times)
            result['response_time'] = result['avg_time']
            result['packets_received'] = len(times)
        
        # Extract packet loss
        loss_pattern = r'\((\d+)% loss\)'
        loss_match = re.search(loss_pattern, output)
        if loss_match:
            result['packet_loss'] = float(loss_match.group(1))
    
    def _parse_unix_ping(self, output: str, result: Dict) -> None:
        """Parse Unix/Linux/Mac ping output"""
        # Extract packet statistics
        packet_pattern = r'(\d+) packets transmitted, (\d+) received'
        packet_match = re.search(packet_pattern, output)
        if packet_match:
            sent = int(packet_match.group(1))
            received = int(packet_match.group(2))
            result['packets_received'] = received
            result['packet_loss'] = ((sent - received) / sent) * 100 if sent > 0 else 100.0
        
        # Extract time statistics
        time_pattern = r'min/avg/max/[a-z]+ = ([\d.]+)/([\d.]+)/([\d.]+)'
        time_match = re.search(time_pattern, output)
        if time_match:
            result['min_time'] = float(time_match.group(1))
            result['avg_time'] = float(time_match.group(2))
            result['max_time'] = float(time_match.group(3))
            result['response_time'] = result['avg_time']
    
    def monitor_multiple_devices(self, ip_addresses: list) -> list:
        """
        Monitor multiple devices
        
        Args:
            ip_addresses: List of IP addresses to monitor
            
        Returns:
            List of ping results for each device
        """
        results = []
        for ip in ip_addresses:
            result = self.ping_device(ip)
            results.append(result)
        
        return results
    
    def continuous_monitor(self, ip_address: str, interval: int = 60, callback=None) -> None:
        """
        Continuously monitor a device at regular intervals
        
        Args:
            ip_address: IP address to monitor
            interval: Time between pings in seconds
            callback: Optional callback function to handle results
        """
        print(f"Starting continuous monitoring of {ip_address} (interval: {interval}s)")
        print("Press Ctrl+C to stop")
        
        try:
            while True:
                result = self.ping_device(ip_address)
                
                if callback:
                    callback(result)
                else:
                    self._print_result(result)
                
                time.sleep(interval)
                
        except KeyboardInterrupt:
            print("\nMonitoring stopped by user")
    
    def _print_result(self, result: Dict) -> None:
        """Print ping result in a formatted way"""
        timestamp = result['timestamp']
        ip = result['ip_address']
        status = result['status']
        
        print(f"\n[{timestamp}] {ip}: {status}")
        
        if result['status'] == 'UP':
            print(f"  Response Time: {result['response_time']:.2f} ms")
            print(f"  Packet Loss: {result['packet_loss']:.1f}%")
            print(f"  Min/Avg/Max: {result['min_time']}/{result['avg_time']:.2f}/{result['max_time']} ms")


# Example usage
if __name__ == "__main__":
    monitor = NetworkMonitor(timeout=2, packet_count=4)
    
    # Test single device
    print("Testing single device ping...")
    result = monitor.ping_device("8.8.8.8")
    monitor._print_result(result)
    
    # Test multiple devices
    print("\n\nTesting multiple devices...")
    devices = ["8.8.8.8", "1.1.1.1", "google.com"]
    results = monitor.monitor_multiple_devices(devices)
    
    for result in results:
        monitor._print_result(result)
