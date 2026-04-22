# AIBES Analytics Dashboard - Windows Server Setup Guide

This guide provides comprehensive instructions for deploying the AIBES Analytics Dashboard application on a Windows Server.

---

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Server Preparation](#server-preparation)
3. [Application Setup](#application-setup)
4. [Database Configuration](#database-configuration)
5. [Production Deployment](#production-deployment)
6. [Windows Service Setup](#windows-service-setup)
7. [Firewall & Security](#firewall--security)
8. [Monitoring & Maintenance](#monitoring--maintenance)
9. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### System Requirements
- **OS**: Windows Server 2016 or later
- **RAM**: Minimum 4GB (8GB+ recommended)
- **Storage**: Minimum 20GB free space
- **Python**: 3.10 or higher
- **Network**: Static IP address recommended

### Required Software
- Python 3.10+ ([Download](https://www.python.org/downloads/windows/))
- Git for Windows (optional but recommended)
- MySQL Server or MariaDB (for database)
- Visual C++ Build Tools (for some Python packages)

---

## Server Preparation

### Step 1: Install Python

1. Download Python from [python.org](https://www.python.org/downloads/windows/)
2. During installation:
   - ✅ Check "Add Python to PATH"
   - ✅ Check "Install pip"
   - ✅ Select "Install for all users"
3. Verify installation:
```powershell
python --version
pip --version
```

### Step 2: Install Visual C++ Build Tools

Many Python packages require compilation. Download from:
[Visual C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/)

### Step 3: Create Application Directory

```powershell
# Create directory structure
mkdir "C:\AIBES_Dashboard"
cd "C:\AIBES_Dashboard"
```

### Step 4: Set Up Virtual Environment

```powershell
# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\Activate.ps1

# If execution policy error, run:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## Application Setup

### Step 1: Copy Application Files

Copy your project files to `C:\AIBES_Dashboard\`:
- `app.py`
- `main.py`
- `requirements.txt`
- `apps/` folder
- `templates/` folder
- `assets/` folder

### Step 2: Install Dependencies

```powershell
# Ensure virtual environment is activated
.\venv\Scripts\Activate.ps1

# Upgrade pip, setuptools, and wheel
python -m pip install --upgrade pip setuptools wheel

# Install requirements
pip install -r requirements.txt

# Verify installation
pip list
```

### Step 3: Verify Application Works

```powershell
# Run the application in development mode
python app.py
```

Access the application at `http://localhost:8050` in your browser.

---

## Database Configuration

### MySQL/MariaDB Setup

#### Option A: Local Database Server

1. **Install MySQL Server**
   - Download from [mysql.com](https://dev.mysql.com/downloads/mysql/)
   - Configure as a service (recommended)
   - Set root password securely

2. **Create Database**
```sql
CREATE DATABASE aibes_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'aibes_user'@'localhost' IDENTIFIED BY 'secure_password';
GRANT ALL PRIVILEGES ON aibes_db.* TO 'aibes_user'@'localhost';
FLUSH PRIVILEGES;
```

#### Option B: Remote Database Server

1. Update connection string in `apps/db_connection.py`:
```python
DATABASE_URL = 'mysql+pymysql://aibes_user:password@remote_server_ip:3306/aibes_db'
```

2. Ensure firewall allows MySQL port (3306) from the web server

### Connection Configuration

Create a `.env` file in `C:\AIBES_Dashboard\`:
```
DATABASE_URL=mysql+pymysql://aibes_user:your_password@localhost:3306/aibes_db
FLASK_ENV=production
SECRET_KEY=your_secret_key_here
DEBUG=False
```

Update `app.py` to use environment variables:
```python
import os
from dotenv import load_dotenv

load_dotenv()
db_url = os.getenv('DATABASE_URL')
```

---

## Production Deployment

### Step 1: Configure for Production

**Modify `main.py`:**
```python
import os
import sys

if getattr(sys, 'frozen', False):
    application_path = sys._MEIPASS
else:
    application_path = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, application_path)

from app import app
import logging
from logging.handlers import RotatingFileHandler

if __name__ == '__main__':
    # Set up logging
    if not os.path.exists('logs'):
        os.mkdir('logs')
    
    file_handler = RotatingFileHandler('logs/aibes.log', maxBytes=10240000, backupCount=10)
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
    ))
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
    
    app.logger.setLevel(logging.INFO)
    app.logger.info('AIBES Analytics startup')
    
    # Use Gunicorn in production (recommended)
    # This runs the Flask app with better concurrency
    port = int(os.environ.get('PORT', 8050))
    app.run(host='0.0.0.0', port=port, debug=False, threaded=True)
```

### Step 2: Configure Gunicorn for Production

```powershell
# Install Gunicorn (already in requirements.txt)
pip install gunicorn

# Create a batch file: run_gunicorn.bat
```

Create `run_gunicorn.bat`:
```batch
@echo off
cd /d C:\AIBES_Dashboard
call venv\Scripts\activate.bat
gunicorn --workers 4 --threads 2 --worker-class gthread --bind 0.0.0.0:8050 --timeout 300 app:app
pause
```

### Step 3: Configure IIS as Reverse Proxy (Recommended)

1. **Install IIS** (on Server Manager)
   - Add role: Web Server (IIS)
   - Enable CGI feature

2. **Install URL Rewrite Module**
   - Download from [Microsoft](https://www.iis.net/downloads/microsoft/url-rewrite)

3. **Create IIS Site**
   - Add New Website pointing to `C:\AIBES_Dashboard`
   - Bind to port 80 (HTTP) or 443 (HTTPS)

4. **Configure web.config** in application root:
```xml
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
    <system.webServer>
        <rewrite>
            <rules>
                <rule name="ReverseProxyInboundRule1" stopProcessing="true">
                    <match url="(.*)" />
                    <conditions>
                        <add input="{HTTP_HOST}" pattern="localhost" />
                    </conditions>
                    <action type="Rewrite" url="http://localhost:8050/{R:1}" />
                </rule>
            </rules>
        </rewrite>
    </system.webServer>
</configuration>
```

---

## Windows Service Setup

### Option A: Using NSSM (Non-Sucking Service Manager)

1. **Download NSSM**
   - Download from [nssm.cc](http://nssm.cc/download)
   - Extract to `C:\nssm\`

2. **Create Service**
```powershell
# Run PowerShell as Administrator
cd C:\nssm\win64

# Install service
.\nssm install AIBES_Dashboard "C:\AIBES_Dashboard\venv\Scripts\python.exe" "C:\AIBES_Dashboard\app.py"

# Set startup directory
.\nssm set AIBES_Dashboard AppDirectory "C:\AIBES_Dashboard"

# Configure to run even when user logs off
.\nssm set AIBES_Dashboard AppNoConsole 1

# Start the service
Start-Service AIBES_Dashboard
```

3. **Manage Service**
```powershell
# Start service
Start-Service AIBES_Dashboard

# Stop service
Stop-Service AIBES_Dashboard

# Check status
Get-Service AIBES_Dashboard

# Remove service (if needed)
.\nssm remove AIBES_Dashboard confirm
```

### Option B: Using Python Windows Service (winsvc.py)

Create `winsvc.py`:
```python
import win32serviceutil
import win32service
import win32event
import servicemanager
import socket
import sys
import os
import time

class AIBESService(win32serviceutil.ServiceFramework):
    _svc_name_ = "AIBES_Dashboard"
    _svc_display_name_ = "AIBES Analytics Dashboard"
    _svc_description_ = "Analytics dashboard application"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.isAlive = True

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        self.isAlive = False

    def SvcDoRun(self):
        servicemanager.LogMsg(servicemanager.EVENTLOG_INFORMATION_TYPE,
                            servicemanager.PYS_SERVICE_STARTED,
                            (self._svc_name_, ''))
        os.chdir('C:\\AIBES_Dashboard')
        os.system('python app.py')

if __name__ == '__main__':
    if len(sys.argv) == 1:
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingleService(AIBESService)
        servicemanager.StartServiceCtrlDispatcher()
    else:
        win32serviceutil.HandleCommandLine(AIBESService)
```

Install service:
```powershell
# Run as Administrator
python winsvc.py install
python winsvc.py start
```

---

## Firewall & Security

### Windows Firewall Configuration

```powershell
# Allow port 8050 (or your app port)
netsh advfirewall firewall add rule name="AIBES Dashboard" dir=in action=allow protocol=tcp localport=8050

# Allow port 3306 if MySQL is local (optional)
netsh advfirewall firewall add rule name="MySQL" dir=in action=allow protocol=tcp localport=3306 remoteip="192.168.x.x"
```

### SSL/TLS Configuration (HTTPS)

1. **Obtain Certificate**
   - Use Let's Encrypt (free)
   - Or purchase from certificate authority

2. **Configure IIS with SSL**
   - Bind site to port 443
   - Select certificate
   - Enable HTTP → HTTPS redirect

3. **Or use Gunicorn with SSL**
```batch
gunicorn --certfile=cert.pem --keyfile=key.pem --bind 0.0.0.0:443 app:app
```

### Security Best Practices

1. **Strong Database Passwords**
   - Use complex passwords (12+ characters)
   - Change default credentials immediately

2. **Environment Variables**
   - Never hardcode sensitive data
   - Use `.env` files (add to `.gitignore`)

3. **Regular Updates**
   - Keep Windows Server updated
   - Update Python packages regularly: `pip list --outdated`

4. **Access Control**
   - Restrict file permissions to application directory
   - Only necessary users should access configuration files

---

## Monitoring & Maintenance

### Enable Application Logging

Add to `app.py`:
```python
import logging
from logging.handlers import RotatingFileHandler
import os

if not os.path.exists('logs'):
    os.makedirs('logs')

handler = RotatingFileHandler('logs/aibes.log', maxBytes=10485760, backupCount=10)
handler.setFormatter(logging.Formatter(
    '%(asctime)s %(levelname)s: %(message)s [%(pathname)s:%(lineno)d]'
))
app.logger.addHandler(handler)
app.logger.setLevel(logging.INFO)
```

### Monitor Service Health

Create `monitor.ps1`:
```powershell
# Check if service is running
$service = Get-Service AIBES_Dashboard
if ($service.Status -eq "Running") {
    Write-Host "Service is running"
} else {
    Write-Host "Service stopped! Attempting restart..."
    Start-Service AIBES_Dashboard
    Start-Sleep -Seconds 5
    if ((Get-Service AIBES_Dashboard).Status -eq "Running") {
        # Send alert email or log
        Write-Host "Service restarted successfully"
    }
}
```

Schedule with Task Scheduler to run every 5 minutes.

### Database Maintenance

```sql
-- Optimize tables (run weekly)
OPTIMIZE TABLE your_table_name;

-- Check database integrity (run monthly)
CHECK TABLE your_table_name;

-- Backup database (run daily)
mysqldump -u aibes_user -p aibes_db > backup_$(date +%Y%m%d).sql
```

---

## Troubleshooting

### Application Won't Start

1. **Check Python path**
```powershell
where python
```

2. **Check virtual environment**
```powershell
.\venv\Scripts\Activate.ps1
python -c "import dash; print(dash.__version__)"
```

3. **Check logs**
```
type logs\aibes.log
```

### Port Already in Use

```powershell
# Find process using port 8050
netstat -ano | findstr :8050

# Kill process (replace PID with actual process ID)
taskkill /PID <PID> /F

# Or change port in app.py
```

### Database Connection Issues

1. **Test MySQL connection**
```powershell
python
>>> from sqlalchemy import create_engine
>>> engine = create_engine('mysql+pymysql://user:pass@localhost/aibes_db')
>>> connection = engine.connect()
>>> print("Connected!")
```

2. **Check MySQL is running**
```powershell
Get-Service MySQL80  # or your version
```

### Service Won't Start

```powershell
# Check service status
Get-Service AIBES_Dashboard

# View event log
Get-EventLog -LogName Application -Source "AIBES_Dashboard" -Newest 10

# Restart service
Restart-Service AIBES_Dashboard
```

### Memory/Performance Issues

1. **Monitor resource usage**
```powershell
Get-Process python | Select-Object ProcessName, CPU, Memory
```

2. **Optimize Gunicorn workers**
```
gunicorn --workers 4 --threads 2 --worker-class gthread app:app
```
   - Recommended workers = (2 × CPU cores) + 1

---

## Maintenance Checklist

- [ ] Daily: Check service is running
- [ ] Weekly: Review application logs
- [ ] Weekly: Optimize database
- [ ] Monthly: Update Python packages
- [ ] Monthly: Backup database and config files
- [ ] Quarterly: Security audit
- [ ] Quarterly: Windows Server updates

---

## Getting Help

If you encounter issues:

1. Check the logs in `logs/aibes.log`
2. Check Windows Event Viewer
3. Verify database connectivity
4. Check firewall rules
5. Review application requirements vs installed packages

---

## Quick Reference - Common Commands

```powershell
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Run application
python app.py

# Run with Gunicorn
gunicorn --workers 4 --bind 0.0.0.0:8050 app:app

# Install updates
pip install --upgrade -r requirements.txt

# Check service status
Get-Service AIBES_Dashboard

# Start service
Start-Service AIBES_Dashboard

# Stop service
Stop-Service AIBES_Dashboard

# View recent logs
Get-Content logs\aibes.log -Tail 50
```

---

**Last Updated**: April 2026  
**Version**: 1.0
