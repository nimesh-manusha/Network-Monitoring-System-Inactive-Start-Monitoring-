"""
Flask API Backend for Network Monitoring System
Provides REST API endpoints for device management and monitoring
"""

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import threading
import time
from datetime import datetime
import os
import sys
from typing import Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.normpath(os.path.join(BASE_DIR, '..', 'frontend'))
STATIC_DIR = os.path.join(FRONTEND_DIR, 'static')
DATABASE_PATH = os.path.normpath(os.path.join(BASE_DIR, '..', 'database', 'network_monitor.db'))

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    from speedtest import Speedtest
except ImportError:  # pragma: no cover - handled at runtime
    Speedtest = None

from network_monitor import NetworkMonitor
from database import DatabaseManager

app = Flask(
    __name__,
    static_folder=STATIC_DIR,
    template_folder=FRONTEND_DIR,
    static_url_path='/static'
)
CORS(app)  # Enable CORS for frontend access

# Initialize components
db = DatabaseManager(DATABASE_PATH)
monitor = NetworkMonitor(timeout=2, packet_count=4)

# Background monitoring thread control
monitoring_active = False
monitoring_thread = None
monitoring_interval = 60  # seconds
speedtest_cache: Optional[dict] = None
SPEEDTEST_CACHE_TTL = 300  # seconds


# ============= Device Management Endpoints =============

@app.route('/api/devices', methods=['GET'])
def get_devices():
    """Get all devices with their current status"""
    try:
        devices = db.get_all_device_status()
        return jsonify({
            'success': True,
            'devices': devices,
            'count': len(devices)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/devices/<int:device_id>', methods=['GET'])
def get_device(device_id):
    """Get specific device information"""
    try:
        device = db.get_device(device_id)
        if not device:
            return jsonify({'success': False, 'error': 'Device not found'}), 404
        
        status = db.get_device_status(device_id)
        device['status'] = status
        
        return jsonify({'success': True, 'device': device})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/devices', methods=['POST'])
def add_device():
    """Add a new device to monitor"""
    try:
        data = request.get_json()
        
        if not data or 'name' not in data or 'ip_address' not in data:
            return jsonify({
                'success': False, 
                'error': 'Name and IP address are required'
            }), 400
        
        device_id = db.add_device(
            name=data['name'],
            ip_address=data['ip_address'],
            description=data.get('description', ''),
            device_type=data.get('device_type', 'Unknown')
        )
        
        # Immediately ping the new device
        result = monitor.ping_device(data['ip_address'])
        db.log_ping_result(device_id, result)
        
        return jsonify({
            'success': True, 
            'device_id': device_id,
            'message': 'Device added successfully'
        }), 201
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/devices/<int:device_id>', methods=['PUT'])
def update_device(device_id):
    """Update device information"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400
        
        success = db.update_device(device_id, **data)
        
        if success:
            return jsonify({'success': True, 'message': 'Device updated successfully'})
        else:
            return jsonify({'success': False, 'error': 'Device not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/devices/<int:device_id>', methods=['DELETE'])
def delete_device(device_id):
    """Delete (deactivate) a device"""
    try:
        success = db.delete_device(device_id)
        
        if success:
            return jsonify({'success': True, 'message': 'Device deleted successfully'})
        else:
            return jsonify({'success': False, 'error': 'Device not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ============= Monitoring Endpoints =============

@app.route('/api/ping/<int:device_id>', methods=['POST'])
def ping_device(device_id):
    """Manually ping a specific device"""
    try:
        device = db.get_device(device_id)
        if not device:
            return jsonify({'success': False, 'error': 'Device not found'}), 404
        
        result = monitor.ping_device(device['ip_address'])
        log_id = db.log_ping_result(device_id, result)
        
        return jsonify({
            'success': True,
            'result': result,
            'log_id': log_id
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/ping-all', methods=['POST'])
def ping_all_devices():
    """Ping all active devices"""
    try:
        devices = db.get_all_devices()
        results = []
        
        for device in devices:
            result = monitor.ping_device(device['ip_address'])
            log_id = db.log_ping_result(device['id'], result)
            results.append({
                'device_id': device['id'],
                'device_name': device['name'],
                'result': result,
                'log_id': log_id
            })
        
        return jsonify({
            'success': True,
            'results': results,
            'count': len(results)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ============= Logs and Statistics Endpoints =============

@app.route('/api/devices/<int:device_id>/logs', methods=['GET'])
def get_device_logs(device_id):
    """Get ping logs for a device"""
    try:
        limit = request.args.get('limit', 100, type=int)
        logs = db.get_device_logs(device_id, limit)
        
        return jsonify({
            'success': True,
            'logs': logs,
            'count': len(logs)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/devices/<int:device_id>/statistics', methods=['GET'])
def get_device_statistics(device_id):
    """Get statistics for a device"""
    try:
        hours = request.args.get('hours', 24, type=int)
        stats = db.get_device_statistics(device_id, hours)
        
        return jsonify({
            'success': True,
            'statistics': stats,
            'period_hours': hours
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ============= Alert Endpoints =============

@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    """Get all unacknowledged alerts"""
    try:
        device_id = request.args.get('device_id', type=int)
        alerts = db.get_unacknowledged_alerts(device_id)
        
        return jsonify({
            'success': True,
            'alerts': alerts,
            'count': len(alerts)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/alerts/<int:alert_id>/acknowledge', methods=['POST'])
def acknowledge_alert(alert_id):
    """Acknowledge an alert"""
    try:
        success = db.acknowledge_alert(alert_id)
        
        if success:
            return jsonify({'success': True, 'message': 'Alert acknowledged'})
        else:
            return jsonify({'success': False, 'error': 'Alert not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ============= Background Monitoring Control =============

def background_monitor():
    """Background thread function to continuously monitor all devices"""
    global monitoring_active
    
    print(f"Background monitoring started (interval: {monitoring_interval}s)")
    
    while monitoring_active:
        try:
            devices = db.get_all_devices()
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Monitoring {len(devices)} devices...")
            
            for device in devices:
                if not monitoring_active:
                    break
                
                result = monitor.ping_device(device['ip_address'])
                db.log_ping_result(device['id'], result)
                print(f"  {device['name']} ({device['ip_address']}): {result['status']}")
            
            # Wait for next interval
            for _ in range(monitoring_interval):
                if not monitoring_active:
                    break
                time.sleep(1)
                
        except Exception as e:
            print(f"Error in background monitoring: {e}")
            time.sleep(5)
    
    print("Background monitoring stopped")


@app.route('/api/monitoring/start', methods=['POST'])
def start_monitoring():
    """Start background monitoring"""
    global monitoring_active, monitoring_thread, monitoring_interval
    
    try:
        if monitoring_active:
            return jsonify({
                'success': False, 
                'error': 'Monitoring is already active'
            }), 400
        
        # Get interval from request if provided
        data = request.get_json() or {}
        monitoring_interval = data.get('interval', 60)
        
        monitoring_active = True
        monitoring_thread = threading.Thread(target=background_monitor, daemon=True)
        monitoring_thread.start()
        
        return jsonify({
            'success': True,
            'message': 'Background monitoring started',
            'interval': monitoring_interval
        })
    except Exception as e:
        monitoring_active = False
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/monitoring/stop', methods=['POST'])
def stop_monitoring():
    """Stop background monitoring"""
    global monitoring_active
    
    try:
        if not monitoring_active:
            return jsonify({
                'success': False,
                'error': 'Monitoring is not active'
            }), 400
        
        monitoring_active = False
        
        return jsonify({
            'success': True,
            'message': 'Background monitoring stopped'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/monitoring/status', methods=['GET'])
def get_monitoring_status():
    """Get monitoring status"""
    return jsonify({
        'success': True,
        'active': monitoring_active,
        'interval': monitoring_interval
    })


# ============= Utility Endpoints =============

def run_speed_test(include_upload: bool = True, force_refresh: bool = False) -> dict:
    """Run a network speed test using speedtest-cli"""
    global speedtest_cache

    if Speedtest is None:
        raise RuntimeError(
            "Speedtest module not installed. Install dependencies with 'pip install speedtest-cli'."
        )

    if not force_refresh and speedtest_cache:
        age = (datetime.now() - speedtest_cache['timestamp']).total_seconds()
        cached_upload_available = speedtest_cache['result']['upload_bps'] is not None
        if age < SPEEDTEST_CACHE_TTL and (include_upload or cached_upload_available):
            return speedtest_cache['result']

    tester = Speedtest()
    tester.get_servers()
    best_server = tester.get_best_server()
    download_bps = tester.download()
    upload_bps = tester.upload() if include_upload else None
    ping_ms = tester.results.ping

    result = {
        'timestamp': datetime.now().isoformat(),
        'server': {
            'sponsor': best_server.get('sponsor'),
            'name': best_server.get('name'),
            'country': best_server.get('country'),
            'id': best_server.get('id'),
        },
        'download_bps': download_bps,
        'download_mbps': round(download_bps / 1_000_000, 2) if download_bps else None,
        'upload_bps': upload_bps,
        'upload_mbps': round(upload_bps / 1_000_000, 2) if upload_bps else None,
        'ping_ms': round(ping_ms, 2) if ping_ms is not None else None
    }

    speedtest_cache = {
        'timestamp': datetime.now(),
        'result': result
    }

    return result


@app.route('/api/network-speed', methods=['POST'])
def network_speed():
    """Run or retrieve the latest network speed test"""
    try:
        payload = request.get_json() or {}
        mode = payload.get('mode', 'full')
        include_upload = mode != 'download-only'
        force = payload.get('force', False)

        result = run_speed_test(include_upload=include_upload, force_refresh=force)

        return jsonify({
            'success': True,
            'result': result
        })
    except RuntimeError as runtime_error:
        return jsonify({'success': False, 'error': str(runtime_error)}), 500
    except Exception as exc:  # pragma: no cover - relies on external API
        return jsonify({'success': False, 'error': f'Failed to run speed test: {exc}'}), 500


# ============= Dashboard Endpoint =============

@app.route('/')
def serve_dashboard():
    """Serve the main dashboard HTML"""
    return send_from_directory(FRONTEND_DIR, 'index.html')


@app.route('/api/health', methods=['GET'])
def health_check():
    """API health check endpoint"""
    return jsonify({
        'success': True,
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    })


# ============= Error Handlers =============

@app.errorhandler(404)
def not_found(e):
    """Handle 404 errors"""
    if request.path.startswith('/api/'):
        return jsonify({'success': False, 'error': 'Endpoint not found'}), 404
    return send_from_directory(FRONTEND_DIR, 'index.html')


@app.errorhandler(500)
def internal_error(e):
    """Handle 500 errors"""
    return jsonify({'success': False, 'error': 'Internal server error'}), 500


# ============= Main =============

if __name__ == '__main__':
    print("=" * 60)
    print("Network Monitoring System - API Server")
    print("=" * 60)
    print("\nStarting Flask server...")
    print("Dashboard: http://localhost:5000")
    print("API Base URL: http://localhost:5000/api")
    print("\nPress Ctrl+C to stop\n")
    
    # Start the server
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)
