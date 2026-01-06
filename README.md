# 🌐 Smart Network Monitoring System

A comprehensive network monitoring solution that tracks device availability, response times, packet loss, and network throughput with a modern web dashboard.

## ✨ Features

- **Real-time Device Monitoring**: Continuously monitor network devices using ICMP ping
- **Live Dashboard**: Beautiful web interface showing device status at a glance
- **Detailed Analytics**: Track response times, packet loss, and uptime statistics
- **Alert System**: Get notified when devices go down
- **Device Management**: Easy add/edit/delete interface for monitored devices
- **Historical Logs**: View complete ping history for each device
- **Background Monitoring**: Automated monitoring at configurable intervals
- **REST API**: Full-featured API for integration with other tools
- **Network Speed Tests**: Measure download, upload, and latency directly from the dashboard

## 🛠️ Tech Stack

- **Backend**: Python 3.7+
  - Flask (Web framework)
  - SQLite (Database)
  - Native ICMP ping functionality
  - Speedtest-cli (Network speed tests)

- **Frontend**:
  - HTML5
  - CSS3 (Modern responsive design)
  - Vanilla JavaScript (No frameworks needed!)

## 📋 Prerequisites

- Python 3.7 or higher (`python` / `py` on Windows, `python3` on macOS/Linux)
- pip (Python package manager)
- Administrator/sudo privileges (for ICMP ping operations)
- Internet access (for optional network speed tests)

## 🚀 Installation & Setup

### Step 1: Clone or Download the Project

```bash
cd "Smart Network Monitoring System"
```

### Step 2: Install Python Dependencies

```bash
pip install -r requirements.txt
# Windows alternative if you use the Python launcher
py -3 -m pip install -r requirements.txt
```

### Step 3: Initialize the Database

No manual action needed—the SQLite database is created automatically on first run.

### Step 4: Start the Server

```bash
cd backend
python app.py
# Windows alternative
py -3 app.py
```

> **Note:** On Linux/macOS you may need elevated privileges (e.g., `sudo python app.py`) for ICMP ping.

### Step 5: Access the Dashboard

Open your browser and visit `http://localhost:5000`.

## 📖 Usage Guide

### Adding Devices

1. Click the **"+ Add Device"** button.
2. Fill in the device information (name, IP/hostname, type, optional description).
3. Submit to save the device and trigger an initial ping.

### Manual Device Ping

- Click the **🔄 Ping** button on any device card to run an on-demand check.

### Background Monitoring

1. Click **"Start Monitoring"** to begin automated checks (default every 60 seconds).
2. Click **"Stop Monitoring"** to pause scheduled pings.

### Viewing Device Details

- Select a device card to view detailed statistics, uptime, and recent logs.

### Managing Alerts

- Alerts appear at the top of the dashboard; dismiss individually or clear all at once.

### Running a Network Speed Test

1. In the **Network Speed Test** card, choose **"Run Full Test"** or **"Download Only"**.
2. Wait 20–60 seconds for results (download/upload Mbps, latency, server details, timestamp).
3. Re-run as needed; results are cached briefly to reduce load.

> Speed tests require an active internet connection and may take up to a minute depending on bandwidth.

## 🔧 Configuration

### Changing Ping Settings

Edit `backend/network_monitor.py`:

```python
monitor = NetworkMonitor(
    timeout=2,        # Ping timeout in seconds
    packet_count=4    # Number of packets to send
)
```

### Changing Monitoring Interval

When starting monitoring via API or dashboard, specify the interval:

```javascript
// In frontend/static/js/app.js
await apiRequest('/monitoring/start', 'POST', { interval: 60 }); // seconds
```

## 📡 API Documentation

### Device Endpoints

- `GET /api/devices` — List all devices with their latest status
- `GET /api/devices/:id` — Retrieve a specific device
- `POST /api/devices` — Add a new device
- `PUT /api/devices/:id` — Update an existing device
- `DELETE /api/devices/:id` — Deactivate a device

### Monitoring Endpoints

- `POST /api/ping/:id` — Ping a single device
- `POST /api/ping-all` — Ping all active devices
- `POST /api/monitoring/start` — Begin background monitoring (`interval` in seconds)
- `POST /api/monitoring/stop` — Stop background monitoring
- `GET /api/monitoring/status` — Read monitoring state
- `POST /api/network-speed` — Run a network speed test (`mode`: `full` or `download-only`, optional `force` flag)

### Logs & Statistics

- `GET /api/devices/:id/logs?limit=100` — Recent ping logs
- `GET /api/devices/:id/statistics?hours=24` — Aggregated stats for the given timeframe

### Alerts

- `GET /api/alerts` — Fetch unacknowledged alerts (optional `device_id` query)
- `POST /api/alerts/:id/acknowledge` — Mark an alert as acknowledged

## 📁 Project Structure

```
Smart Network Monitoring System/
├── backend/
│   ├── app.py                 # Flask API server
│   ├── database.py            # SQLite data layer
│   └── network_monitor.py     # ICMP monitoring engine
├── frontend/
│   ├── index.html             # Dashboard
│   └── static/
│       ├── css/
│       │   └── style.css      # Styling
│       └── js/
│           └── app.js         # Front-end logic
├── database/                  # SQLite file (auto-created)
├── devices_config.txt         # Sample device list
├── requirements.txt           # Python dependencies
├── start.bat                  # Windows quick-start
├── start.sh                   # macOS/Linux quick-start
└── README.md                  # Documentation
```

## 🎯 Use Cases

- **Home Networks**: Monitor routers, NAS devices, and smart appliances
- **Small Offices**: Track critical infrastructure and shared resources
- **Server Monitoring**: Watch public services and APIs for downtime
- **Learning Tool**: Practice networking, backend, and frontend skills
- **DevOps Starter**: Seed project for broader observability platforms

## 🔒 Security Notes

- Runs on localhost by default; secure it before exposing externally
- Add authentication and HTTPS for production deployments
- Enable rate limiting and structured logging for API protection
- Store secrets and credentials with environment variables or vaults

## 🐛 Troubleshooting

### "Permission denied" when pinging

- **Windows**: Run the terminal as Administrator
- **Linux/macOS**: Use `sudo python app.py` or grant ICMP capabilities

### Port 5000 already in use

- Edit `backend/app.py` and change `port=5000` to another free port.

### Database locked error

- Stop other running instances. Delete `database/network_monitor.db` if needed (data loss warning).

### "Python was not found" on Windows

- Install Python 3 from [python.org](https://www.python.org/downloads/)
- Select "Add Python to PATH" during installation
- Re-run `start.bat` or launch the server with `py -3 app.py` from `backend`

### Speed test fails with "Speedtest module not installed"

- Run `pip install -r requirements.txt`
- Confirm your machine has an active internet connection

## 🚀 Future Enhancements

- [ ] Email/SMS notifications
- [ ] SNMP support for richer device metrics
- [ ] Grafana / Prometheus integration
- [ ] Multi-user authentication
- [ ] Mobile-friendly progressive web app
- [ ] Docker / container packaging
- [ ] Advanced graphing and analytics
- [ ] Network topology visualization
- [ ] Custom alert thresholds per device
- [ ] Scheduled speed tests with historical charts

## 📝 License

Open source for educational and personal use.

## 🤝 Contributing

Pull requests, feature suggestions, and documentation improvements are very welcome!

## 💡 Learning Resources

This project showcases:
- **Networking**: ICMP, latency, packet loss
- **Backend**: RESTful APIs, threading, subprocess management
- **Database**: Relational design, SQL queries
- **Frontend**: Fetch API, DOM manipulation, responsive layouts
- **DevOps**: Monitoring, alerting, observability basics

## 📞 Support

For issues and questions:
- Check the troubleshooting section
- Review the code comments
- Experiment with the API using tools like Postman

---

**Built with ❤️ for learning and network monitoring**

Happy Monitoring! 🎉
