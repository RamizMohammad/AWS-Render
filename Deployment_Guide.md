
# AWS EC2 FastAPI Deployment Guide

This document contains all encountered errors, their solutions, commands, and configuration files created during the deployment of the FastAPI Confess application on EC2.

---

## 1. **Service File: confess.service**
**Path:** `/etc/systemd/system/confess.service`

### Content:
```
[Unit]
Description=FastAPI Confess Application
After=network.target

[Service]
User=ec2-user
Group=ec2-user
WorkingDirectory=/home/ec2-user/AwsConfess/AWSConfessServer
ExecStart=/home/ec2-user/miniconda3/envs/confessaws/bin/uvicorn server.Routes:app --host 0.0.0.0 --port 10000
Restart=always
RestartSec=5
EnvironmentFile=/home/ec2-user/AwsConfess/AWSConfessServer/.confess_env

[Install]
WantedBy=multi-user.target
```

---

## 2. **Environment File: .confess_env**
**Path:** `/home/ec2-user/AwsConfess/AWSConfessServer/.confess_env`

Contains environment variables like `BOT_TOKEN`, `CHAT_ID`, `FIREBASE_CREDENTIALS`, etc.

---

## 3. **GitHub Actions Workflow: deploy.yaml**
**Path:** `.github/workflows/deploy.yaml`

Used to automate deployment via GitHub Actions.

### Content:
```
name: Deploy to EC2

on:
  push:
    branches:
      - main

jobs:
  deploy:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout code
        uses: actions/checkout@v3

      - name: Setup SSH
        run: |
          mkdir -p ~/.ssh
          echo "$EC2_SSH_KEY" > ~/.ssh/id_rsa
          chmod 600 ~/.ssh/id_rsa

      - name: Deploy to EC2
        run: |
          ssh -o StrictHostKeyChecking=no ec2-user@<EC2_PUBLIC_IP> 'bash /home/ec2-user/deploy.sh'
```

---

## 4. **Deployment Script: deploy.sh**
**Path:** `/home/ec2-user/deploy.sh`

### Content:
```
#!/bin/bash
cd /home/ec2-user/AwsConfess/AWSConfessServer

# Fetch latest code
git pull origin main

# Activate environment
source /home/ec2-user/miniconda3/etc/profile.d/conda.sh
conda activate confessaws

# Install dependencies
pip install -r requirements.txt

# Restart service
sudo systemctl restart confess.service
```

---

## 5. **Key Commands**
### Service Management:
```
sudo systemctl daemon-reload
sudo systemctl enable confess
sudo systemctl start confess
sudo systemctl restart confess
sudo systemctl status confess
journalctl -u confess.service -n 50 --no-pager
```

### Git Commands:
```
git remote -v
git pull origin main
```

### SSH Key Generation:
```
ssh-keygen -t rsa -b 4096 -C "your_email@example.com"
cat ~/.ssh/id_rsa.pub
```

### File Copy to EC2:
```
scp <local_file> ec2-user@<EC2_PUBLIC_IP>:/home/ec2-user/
```

---

## 6. **Common Errors & Solutions**
### **Error:** `AttributeError: 'ConfessServer' object has no attribute 'db'`
**Solution:** Ensure `self.db` is initialized only after Firebase connection succeeds.

### **Error:** `IndentationError: expected an indented block after function definition`
**Solution:** Fix incorrect indentation inside `__init__` function.

### **Error:** `Permission denied (publickey,gssapi-keyex,gssapi-with-mic)` during `scp`
**Solution:** Add your public SSH key to `~/.ssh/authorized_keys` on EC2.

### **Error:** `ssh-add - Error loading key "(stdin)"`
**Solution:** Ensure `id_rsa` is properly formatted (no extra spaces or carriage returns).

---

## 7. **Paths of Important Files**
- **Service File:** `/etc/systemd/system/confess.service`
- **Environment File:** `/home/ec2-user/AwsConfess/AWSConfessServer/.confess_env`
- **Deploy Script:** `/home/ec2-user/deploy.sh`
- **GitHub Workflow:** `/home/ec2-user/AwsConfess/AWSConfessServer/.github/workflows/deploy.yaml`
- **FastAPI App Root:** `/home/ec2-user/AwsConfess/AWSConfessServer`
