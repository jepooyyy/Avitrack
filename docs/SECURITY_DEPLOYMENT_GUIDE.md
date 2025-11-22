# 🔒 AVICAST Security Deployment Guide
**Multi-User Security Configuration for CENRO Deployment**

## 📋 **Security Checklist Status**

### ✅ **COMPLETED - Rate Limiting Implementation**
- **Login attempts**: 5 per minute per IP address
- **API endpoints**: 100 requests per hour per IP
- **Image uploads**: 10 uploads per hour per user
- **Admin actions**: 50 actions per hour per user
- **General requests**: 200 requests per hour per IP

### ✅ **COMPLETED - Comprehensive Audit Logging**
- **All user actions** logged with timestamps and IP addresses
- **Admin operations** tracked with detailed metadata
- **Failed access attempts** recorded for security monitoring
- **File uploads/downloads** logged for compliance
- **Database changes** tracked with user attribution

### ✅ **COMPLETED - Security Headers & Middleware**
- **X-Content-Type-Options**: Prevents MIME type sniffing
- **X-Frame-Options**: Prevents clickjacking attacks
- **X-XSS-Protection**: Enables browser XSS filtering
- **Referrer-Policy**: Controls referrer information
- **Permissions-Policy**: Restricts browser features

---

## 🛡️ **Local Network Firewall Configuration**

### **Windows Firewall Rules (CENRO Deployment)**

#### **Step 1: Allow Local Network Access Only**
```cmd
# Allow AVICAST on port 8000 for local network only
netsh advfirewall firewall add rule name="AVICAST Local Network" dir=in action=allow protocol=TCP localport=8000 remoteip=192.168.0.0/16,10.0.0.0/8,172.16.0.0/12

# Block external access to port 8000
netsh advfirewall firewall add rule name="AVICAST Block External" dir=in action=block protocol=TCP localport=8000 remoteip=any
```

#### **Step 2: Configure Network Interface**
```cmd
# Check current network configuration
ipconfig /all

# Set static IP for server (recommended)
netsh interface ip set address "Local Area Connection" static 192.168.1.100 255.255.255.0 192.168.1.1
```

#### **Step 3: Router Configuration**
```bash
# Configure WiFi router for CENRO office
# 1. Set router IP: 192.168.1.1
# 2. Enable DHCP range: 192.168.1.100-192.168.1.200
# 3. Disable WPS and guest network
# 4. Set strong WiFi password (WPA3 recommended)
# 5. Enable MAC address filtering (optional)
```

### **Linux Firewall Rules (Alternative)**

#### **UFW Configuration**
```bash
# Install UFW if not present
sudo apt install ufw

# Allow local network access
sudo ufw allow from 192.168.0.0/16 to any port 8000
sudo ufw allow from 10.0.0.0/8 to any port 8000
sudo ufw allow from 172.16.0.0/12 to any port 8000

# Block external access
sudo ufw deny 8000

# Enable firewall
sudo ufw enable
```

#### **iptables Configuration**
```bash
# Allow local network
iptables -A INPUT -p tcp --dport 8000 -s 192.168.0.0/16 -j ACCEPT
iptables -A INPUT -p tcp --dport 8000 -s 10.0.0.0/8 -j ACCEPT
iptables -A INPUT -p tcp --dport 8000 -s 172.16.0.0/12 -j ACCEPT

# Block external access
iptables -A INPUT -p tcp --dport 8000 -j DROP
```

---

## 🔐 **Multi-User Security Features**

### **Account Lockout Protection**
- **Failed login attempts**: 5 attempts trigger 1-hour lockout
- **IP-based blocking**: Prevents brute force attacks
- **User-based blocking**: Protects individual accounts
- **Automatic unlock**: After 1-hour cooldown period

### **Session Security**
- **Session timeout**: 1 hour of inactivity
- **Secure cookies**: HTTPOnly and SameSite protection
- **CSRF protection**: All forms protected
- **Session fixation**: Prevented by regenerating session IDs

### **Role-Based Access Control**
- **SUPERADMIN**: Full system access, admin system only
- **ADMIN**: Main system access, user management
- **FIELD_WORKER**: Limited access, data entry only
- **Middleware enforcement**: Automatic role-based redirects

### **Audit Trail**
- **Login/logout events**: Timestamped with IP addresses
- **Data modifications**: All changes tracked
- **File operations**: Upload/download logging
- **Admin actions**: Detailed operation logs
- **Failed attempts**: Security event logging

---

## 🚀 **Deployment Steps**

### **Step 1: Pre-Deployment Security Check**
```bash
# 1. Verify firewall rules
netsh advfirewall firewall show rule name="AVICAST Local Network"

# 2. Test local network access
ping 192.168.1.100  # Server IP

# 3. Check port accessibility
telnet 192.168.1.100 8000  # Should connect from local network
```

### **Step 2: Server Configuration**
```bash
# 1. Start AVICAST with production settings
python manage.py runserver 0.0.0.0:8000 --settings=avicast_project.settings.production

# 2. Verify security headers
curl -I http://192.168.1.100:8000

# 3. Test rate limiting
# Try 6 login attempts in 1 minute - should be blocked
```

### **Step 3: User Account Setup**
```bash
# 1. Create CENRO user accounts
python manage.py shell
>>> from apps.users.models import User
>>> User.objects.create_user(
...     employee_id="25-0118-001",
...     password="secure_password_123",
...     first_name="John",
...     last_name="Doe",
...     role="ADMIN"
... )

# 2. Verify account creation
python manage.py check
```

### **Step 4: Network Testing**
```bash
# 1. Test from local network (should work)
curl http://192.168.1.100:8000

# 2. Test from external network (should fail)
# Use mobile hotspot or external connection
curl http://192.168.1.100:8000  # Should timeout/refuse connection
```

---

## 📊 **Security Monitoring**

### **Daily Security Checks**
```bash
# 1. Check failed login attempts
python manage.py shell
>>> from apps.users.models import UserActivity
>>> UserActivity.objects.filter(activity_type='LOGIN_FAILED').count()

# 2. Review admin actions
>>> UserActivity.objects.filter(activity_type='ADMIN_ACTION').order_by('-timestamp')[:10]

# 3. Check for suspicious activity
>>> UserActivity.objects.filter(severity='HIGH').order_by('-timestamp')[:5]
```

### **Weekly Security Reports**
```bash
# Generate security report
python manage.py shell
>>> from apps.users.models import UserActivity
>>> from datetime import datetime, timedelta
>>> 
>>> # Get last week's activities
>>> week_ago = datetime.now() - timedelta(days=7)
>>> activities = UserActivity.objects.filter(timestamp__gte=week_ago)
>>> 
>>> # Count by type
>>> for activity_type in activities.values_list('activity_type', flat=True).distinct():
...     count = activities.filter(activity_type=activity_type).count()
...     print(f"{activity_type}: {count}")
```

### **Monthly Security Audit**
```bash
# 1. Review user accounts
python manage.py shell
>>> from apps.users.models import User
>>> User.objects.filter(is_active=True).count()
>>> User.objects.filter(last_login__lt=datetime.now() - timedelta(days=30)).count()

# 2. Check system logs
>>> import os
>>> log_file = "logs/django.log"
>>> if os.path.exists(log_file):
...     with open(log_file, 'r') as f:
...         lines = f.readlines()
...         print(f"Total log entries: {len(lines)}")
```

---

## 🚨 **Security Incident Response**

### **Suspicious Activity Detection**
1. **Multiple failed logins** from same IP
2. **Unusual admin actions** outside business hours
3. **High volume requests** from single user
4. **Access attempts** from unknown IPs

### **Incident Response Steps**
```bash
# 1. Immediate response
# Block suspicious IP
netsh advfirewall firewall add rule name="Block Suspicious IP" dir=in action=block remoteip=192.168.1.50

# 2. Investigate
python manage.py shell
>>> from apps.users.models import UserActivity
>>> UserActivity.objects.filter(ip_address='192.168.1.50').order_by('-timestamp')

# 3. Notify administrators
# Send email alert or create notification
```

### **Recovery Procedures**
```bash
# 1. Unblock legitimate users
netsh advfirewall firewall delete rule name="Block Suspicious IP"

# 2. Reset user passwords if compromised
python manage.py shell
>>> from apps.users.models import User
>>> user = User.objects.get(employee_id="25-0118-001")
>>> user.set_password("new_secure_password")
>>> user.save()

# 3. Review and update security policies
```

---

## 📋 **Security Compliance Checklist**

### **✅ Network Security**
- [ ] Firewall configured to block external access
- [ ] Local network access only (192.168.x.x, 10.x.x.x, 172.16.x.x)
- [ ] Strong WiFi password (WPA3)
- [ ] Router security features enabled

### **✅ Application Security**
- [ ] Rate limiting enabled on all endpoints
- [ ] Account lockout after 5 failed attempts
- [ ] Session timeout configured (1 hour)
- [ ] CSRF protection enabled
- [ ] Security headers implemented

### **✅ User Management**
- [ ] Role-based access control enforced
- [ ] Strong password requirements
- [ ] Regular password changes encouraged
- [ ] Inactive accounts disabled

### **✅ Audit & Monitoring**
- [ ] All user actions logged
- [ ] Failed access attempts tracked
- [ ] Admin operations audited
- [ ] Security events monitored
- [ ] Regular security reports generated

### **✅ Data Protection**
- [ ] Local storage only (no cloud)
- [ ] Database backups encrypted
- [ ] File uploads validated
- [ ] Sensitive data access logged

---

## 🔧 **Troubleshooting**

### **Common Issues**

#### **Rate Limiting Too Strict**
```python
# Adjust rate limits in settings/production.py
RATELIMIT_RULES = {
    "login": "10/m",  # Increase from 5/m to 10/m
    "api": "200/h",   # Increase from 100/h to 200/h
}
```

#### **Firewall Blocking Legitimate Users**
```cmd
# Check firewall rules
netsh advfirewall firewall show rule name="AVICAST Local Network"

# Add specific IP if needed
netsh advfirewall firewall add rule name="AVICAST Specific IP" dir=in action=allow protocol=TCP localport=8000 remoteip=192.168.1.50
```

#### **Audit Logging Performance**
```python
# Optimize logging in settings/production.py
LOGGING = {
    'loggers': {
        'apps.common.middleware': {
            'level': 'WARNING',  # Reduce verbosity
        },
    },
}
```

---

## 📞 **Support & Maintenance**

### **Regular Maintenance Tasks**
- **Weekly**: Review security logs and failed attempts
- **Monthly**: Update user passwords and review access
- **Quarterly**: Security audit and policy review
- **Annually**: Full security assessment and updates

### **Emergency Contacts**
- **System Administrator**: [CENRO IT Contact]
- **Security Officer**: [CENRO Security Contact]
- **Technical Support**: [Development Team Contact]

---

**🔒 Security is everyone's responsibility. Report suspicious activity immediately.**

**Last Updated**: January 2025  
**Version**: 1.0  
**Status**: Production Ready
