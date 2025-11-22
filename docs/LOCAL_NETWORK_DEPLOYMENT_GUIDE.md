# AVICAST Local Network Deployment Guide

## Overview
This guide covers different deployment options for running AVICAST on a local network (office, laboratory, or local environment) where multiple users need to access the same system and database.

## 🐳 Option 1: Docker Deployment (Recommended)

### Prerequisites
- Docker and Docker Compose installed on the server
- Minimum 4GB RAM, 20GB disk space
- Network access for all client machines

### Quick Start
```bash
# 1. Clone the repository
git clone <your-repo-url>
cd platform-avicast

# 2. Configure environment
cp env.example .env
# Edit .env with your settings

# 3. Start the system
docker-compose up -d

# 4. Access the system
# Open browser: http://SERVER_IP_ADDRESS
```

### Docker Benefits
- ✅ **Easy Setup**: One command deployment
- ✅ **Consistent Environment**: Same setup everywhere
- ✅ **Easy Updates**: Simple update process
- ✅ **Isolation**: No conflicts with system packages
- ✅ **Scalable**: Easy to add more services

## 🖥️ Option 2: Direct Django Server (Simple)

### For Small Teams (2-5 users)
```bash
# On the main server PC
cd platform-avicast

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Start server (accessible from network)
python manage.py runserver 0.0.0.0:8000
```

### Access from Other PCs
```
http://SERVER_IP_ADDRESS:8000
```

### Simple Setup Benefits
- ✅ **Quick Setup**: No additional software needed
- ✅ **Direct Access**: Simple network access
- ✅ **Easy Debugging**: Direct Django development server

### Limitations
- ❌ **Not Production Ready**: Development server only
- ❌ **No Auto-Restart**: Manual restart on crashes
- ❌ **Limited Performance**: Not optimized for multiple users

## 🏗️ Option 3: Production Server Setup (Advanced)

### Prerequisites
- Ubuntu/CentOS server
- PostgreSQL installed
- Nginx installed
- Python 3.11+ installed

### Setup Steps
```bash
# 1. Install system dependencies
sudo apt update
sudo apt install python3.11 python3.11-venv postgresql nginx

# 2. Setup PostgreSQL
sudo -u postgres createdb avicast
sudo -u postgres createuser avicast_user

# 3. Clone and setup application
git clone <your-repo-url>
cd platform-avicast
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 4. Configure Django
cp env.example .env
# Edit .env with database settings

# 5. Setup database
python manage.py migrate
python manage.py collectstatic

# 6. Configure Nginx
sudo cp nginx.conf /etc/nginx/sites-available/avicast
sudo ln -s /etc/nginx/sites-available/avicast /etc/nginx/sites-enabled/

# 7. Start services
sudo systemctl start nginx
python manage.py runserver 0.0.0.0:8000
```

## 🌐 Network Configuration

### Finding Server IP Address
```bash
# Windows
ipconfig

# Linux/Mac
ifconfig
# or
ip addr show
```

### Firewall Configuration
```bash
# Ubuntu/Debian
sudo ufw allow 8000
sudo ufw allow 80
sudo ufw allow 443

# CentOS/RHEL
sudo firewall-cmd --permanent --add-port=8000/tcp
sudo firewall-cmd --permanent --add-port=80/tcp
sudo firewall-cmd --permanent --add-port=443/tcp
sudo firewall-cmd --reload
```

### Client Machine Access
- **Web Browser**: `http://SERVER_IP:8000`
- **Same Network**: All PCs on same network can access
- **Different Networks**: Configure router port forwarding

## 👥 Multi-User Access

### User Management
1. **SUPERADMIN**: Create admin accounts
2. **ADMIN**: Create field worker accounts
3. **FIELD_WORKER**: Use the system for operations

### Default Credentials
- **Superadmin ID**: `010101`
- **Password**: `avicast123`
- **Change on first login**

### Role-Based Access
- **SUPERADMIN**: Full system access, user management
- **ADMIN**: Operational access, no user management
- **FIELD_WORKER**: Basic operational access only

## 📊 Database Sharing

### Centralized Database
- All users access the same PostgreSQL database
- Real-time data synchronization
- Consistent data across all users

### Data Backup
```bash
# Daily backup script
pg_dump -h localhost -U avicast_user avicast > backup_$(date +%Y%m%d).sql
```

## 🔧 Maintenance

### Updates
```bash
# Docker method
docker-compose down
git pull
docker-compose up -d

# Direct method
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic
```

### Monitoring
- Check server logs: `docker-compose logs web`
- Monitor database: `docker-compose logs db`
- System resources: `htop` or Task Manager

## 🚀 Performance Optimization

### For 10+ Users
- Use PostgreSQL instead of SQLite
- Enable Redis caching
- Use Nginx reverse proxy
- Configure static file serving

### For 50+ Users
- Use Docker with multiple web containers
- Load balancer configuration
- Database connection pooling
- CDN for static files

## 📱 Mobile Access

### Responsive Design
- AVICAST is mobile-friendly
- Access from tablets and phones
- Touch-optimized interface

### Network Requirements
- Stable WiFi connection
- Minimum 1 Mbps bandwidth per user
- Low latency for real-time features

## 🔒 Security Considerations

### Local Network Security
- Configure firewall rules
- Use HTTPS in production
- Regular security updates
- User access controls

### Data Protection
- Regular database backups
- User activity logging
- Secure password policies
- Network isolation

## 📋 Deployment Checklist

### Server Setup
- [ ] Install Docker (for Docker deployment)
- [ ] Configure network access
- [ ] Setup firewall rules
- [ ] Test server connectivity

### Application Setup
- [ ] Clone repository
- [ ] Configure environment variables
- [ ] Run database migrations
- [ ] Create superuser account
- [ ] Test application access

### Client Access
- [ ] Configure client machines
- [ ] Test network connectivity
- [ ] Verify user access
- [ ] Train users on system

## 🆘 Troubleshooting

### Common Issues
1. **Connection Refused**: Check firewall and server IP
2. **Database Errors**: Verify database configuration
3. **Static Files Missing**: Run `collectstatic`
4. **Permission Errors**: Check file permissions

### Support
- Check logs: `docker-compose logs`
- Verify network: `ping SERVER_IP`
- Test database: `python manage.py dbshell`

---

**Choose the deployment method that best fits your team size and technical requirements!**
