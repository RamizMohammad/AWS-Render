
# FastAPI EC2 Deployment Troubleshooting & Command Reference

---

## 1. Systemd Service Setup
### Error: Service failed to start with status=1/FAILURE.
**Cause**: Wrong module path in `ExecStart` or missing dependencies.

**Solution**:
- Correct the path:
```ini
ExecStart=/home/ec2-user/miniconda3/envs/confessaws/bin/uvicorn server.Routes:app --host 0.0.0.0 --port 10000
```
- Ensure correct `WorkingDirectory`:
```ini
WorkingDirectory=/home/ec2-user/AwsConfess/AWSConfessServer
```
- Reload and restart the service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable confess.service
sudo systemctl restart confess.service
```

---

## 2. IndentationError in Python Code
### Error:
```
IndentationError: expected an indented block after function definition
```
**Cause**: Wrong indentation in `Databaseconfig.py` `__init__` function.

**Solution**:
Ensure code starts with 4 spaces after `def __init__(self):`
```python
def __init__(self):
    self.botToken = os.environ["BOT_TOKEN"]
    self.chatId = os.environ["CHAT_ID"]
```

---

## 3. Missing Environment Variables
### Error:
```
KeyError: 'BOT_TOKEN'
```
**Cause**: Environment variables not passed to `systemd`.

**Solution**:
- Create `.confess_env` in project root:
```
BOT_TOKEN=xxxx
CHAT_ID=xxxx
BUCKET_NAME=xxxx
```
- Add to service file:
```ini
EnvironmentFile=/home/ec2-user/AwsConfess/AWSConfessServer/.confess_env
```

---

## 4. Firestore Connection Error
### Error:
```
AttributeError: 'ConfessServer' object has no attribute 'db'
```
**Cause**: `firestore.client()` initialization failed due to wrong credentials or missing Firebase setup.

**Solution**:
Ensure valid JSON in `FIREBASE_CREDENTIALS` env variable:
```python
cred_json = json.loads(os.environ["FIREBASE_CREDENTIALS"])
cred = credentials.Certificate(cred_json)
firebase_admin.initialize_app(cred, {'storageBucket': self.BUCKET_NAME})
self.db = firestore.client()
```

---

## 5. Git Pull Not Updating Code
### Error: Code on EC2 not updated even after `git pull`.
**Cause**: SSH key not configured properly for GitHub.

**Solution**:
- Generate SSH key on local:
```bash
ssh-keygen -t rsa -b 4096 -C "your_email@example.com"
```
- Add public key (`id_rsa.pub`) to GitHub → **Settings > Deploy Keys**.
- Test from EC2:
```bash
ssh -T git@github.com
```

---

## 6. GitHub Actions Deployment
### Steps:
- Created `.github/workflows/deploy.yaml`:
```yaml
name: Deploy to EC2

on:
  push:
    branches:
      - main

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v3

      - name: Deploy to EC2
        run: |
          ssh -o StrictHostKeyChecking=no ec2-user@<EC2-IP> << 'EOF'
          cd /home/ec2-user/AwsConfess/AWSConfessServer
          git pull origin main
          source /home/ec2-user/miniconda3/etc/profile.d/conda.sh
          conda activate confessaws
          pip install -r requirements.txt
          sudo systemctl restart confess.service
          EOF
```

---

## 7. Key Commands
### Service Management
```bash
sudo systemctl start confess.service
sudo systemctl stop confess.service
sudo systemctl restart confess.service
sudo systemctl status confess.service
```

### View Logs
```bash
journalctl -u confess.service -n 50 --no-pager
journalctl -u confess.service -f
```

### Git Commands
```bash
git pull origin main
git status
git log --oneline -n 5
```

### Environment Variables
```bash
cat /home/ec2-user/AwsConfess/AWSConfessServer/.confess_env
```

---

## 8. Zero-Downtime Deployment Plan
- Deploy to a staging directory: `AWSConfessServer_new/`
- Run tests/build.
- Swap symlink:
```bash
ln -sfn AWSConfessServer_new AWSConfessServer
sudo systemctl reload confess.service
```
This ensures the old code keeps running until the new version is ready.
