# CRM Agent Deployment

This document explains how to deploy the `crm agent.txt` file to the remote server `95.217.222.62` in the `/srv/crm` directory.

## Files

- `crm agent.txt` - The CRM AI agents specification file
- `deploy_crm_agent.py` - Python deployment script with full functionality
- `deploy.sh` - Simple bash wrapper script for easy deployment

## Prerequisites

1. **SSH Access**: You need SSH access to the target server (95.217.222.62)
2. **SSH Key**: A private SSH key that has access to the server
3. **Python 3**: Python 3 installed on your system
4. **OpenSSH Client**: `ssh` and `scp` commands available

## Quick Deployment

### Option 1: Using the bash wrapper (Recommended)
```bash
# Using default settings (user: root, key: ~/.ssh/id_rsa)
./deploy.sh

# Using custom SSH user
./deploy.sh ubuntu

# Using custom SSH user and key path
./deploy.sh ubuntu ~/.ssh/my_custom_key
```

### Option 2: Using the Python script directly
```bash
# Using default settings
python3 deploy_crm_agent.py

# Using environment variables
SSH_USER=ubuntu SSH_KEY_PATH=~/.ssh/my_key python3 deploy_crm_agent.py
```

## Configuration

The deployment can be configured using environment variables:

- `SSH_USER`: SSH username (default: `root`)
- `SSH_KEY_PATH`: Path to SSH private key (default: `~/.ssh/id_rsa`)

## What the deployment does

1. **Validates prerequisites**: Checks if the source file exists and required tools are available
2. **Tests SSH connection**: Verifies connectivity to the target server
3. **Creates remote directory**: Ensures `/srv/crm` directory exists on the target server
4. **Deploys file**: Copies `crm agent.txt` to the remote server using SCP
5. **Verifies deployment**: Confirms the file was successfully transferred

## Target Location

After successful deployment, the file will be located at:
```
95.217.222.62:/srv/crm/crm agent.txt
```

## Troubleshooting

### Connection Issues
- Ensure your SSH key has proper permissions (`chmod 600 ~/.ssh/id_rsa`)
- Verify the SSH key is added to the server's authorized_keys
- Check if the server is accessible and the SSH service is running

### Permission Issues
- Make sure the SSH user has write permissions to `/srv/crm`
- The script will attempt to create the directory if it doesn't exist

### File Not Found
- Ensure you're running the deployment from the same directory as `crm agent.txt`
- Check that the file exists and has proper read permissions

## Security Notes

- The deployment uses SSH key-based authentication
- All connections use SSH/SCP for secure file transfer
- No passwords or sensitive data are stored in the scripts

## Example Output

```
CRM Agent Deployment Tool
==============================
2024-01-01 12:00:00 - INFO - SCP tool is available
2024-01-01 12:00:01 - INFO - SSH connection to 95.217.222.62 successful
2024-01-01 12:00:02 - INFO - Remote directory /srv/crm/ is ready
2024-01-01 12:00:03 - INFO - Successfully deployed 'crm agent.txt' to 95.217.222.62:/srv/crm/crm agent.txt
2024-01-01 12:00:04 - INFO - Deployment verification successful:
-rw-r--r-- 1 root root 6905 Jan  1 12:00 /srv/crm/crm agent.txt
2024-01-01 12:00:04 - INFO - CRM Agent file deployment completed successfully!

✅ Deployment completed successfully!
```