#!/bin/bash
# Simple wrapper script for deploying CRM agent file
# Usage: ./deploy.sh [ssh_user] [ssh_key_path]

echo "CRM Agent Deployment Script"
echo "==========================="

# Set default values
SSH_USER=${1:-root}
SSH_KEY_PATH=${2:-~/.ssh/id_rsa}

echo "Target server: 95.217.222.62"
echo "SSH User: $SSH_USER"
echo "SSH Key: $SSH_KEY_PATH"
echo ""

# Export environment variables for the Python script
export SSH_USER
export SSH_KEY_PATH

# Run the Python deployment script
python3 deploy_crm_agent.py

exit $?