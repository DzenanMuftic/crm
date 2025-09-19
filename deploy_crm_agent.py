#!/usr/bin/env python3
"""
Deployment script to push crm agent.txt file to remote server.
This script handles secure file transfer to 95.217.222.62:/srv/crm/
"""

import os
import sys
import subprocess
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class CRMAgentDeployer:
    def __init__(self):
        self.source_file = "crm agent.txt"
        self.target_server = "95.217.222.62"
        self.target_path = "/srv/crm/"
        self.ssh_user = os.environ.get('SSH_USER', 'root')  # Default to root, can be overridden
        self.ssh_key_path = os.environ.get('SSH_KEY_PATH', '~/.ssh/id_rsa')
        
    def validate_prerequisites(self):
        """Check if required files and tools are available"""
        # Check if source file exists
        if not os.path.exists(self.source_file):
            logger.error(f"Source file '{self.source_file}' not found in current directory")
            return False
            
        # Check if ssh/scp is available
        try:
            subprocess.run(['scp', '--help'], capture_output=True, check=True)
            logger.info("SCP tool is available")
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.error("SCP tool not found. Please install openssh-client")
            return False
            
        return True
    
    def test_connection(self):
        """Test SSH connection to the target server"""
        try:
            cmd = [
                'ssh', 
                '-o', 'ConnectTimeout=10',
                '-o', 'BatchMode=yes',
                f'{self.ssh_user}@{self.target_server}',
                'echo "Connection test successful"'
            ]
            
            if self.ssh_key_path and self.ssh_key_path != '~/.ssh/id_rsa':
                cmd.insert(1, '-i')
                cmd.insert(2, os.path.expanduser(self.ssh_key_path))
                
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            
            if result.returncode == 0:
                logger.info(f"SSH connection to {self.target_server} successful")
                return True
            else:
                logger.error(f"SSH connection failed: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("SSH connection timed out")
            return False
        except Exception as e:
            logger.error(f"SSH connection error: {str(e)}")
            return False
    
    def create_remote_directory(self):
        """Ensure the target directory exists on the remote server"""
        try:
            cmd = [
                'ssh',
                f'{self.ssh_user}@{self.target_server}',
                f'mkdir -p {self.target_path}'
            ]
            
            if self.ssh_key_path and self.ssh_key_path != '~/.ssh/id_rsa':
                cmd.insert(1, '-i')
                cmd.insert(2, os.path.expanduser(self.ssh_key_path))
                
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                logger.info(f"Remote directory {self.target_path} is ready")
                return True
            else:
                logger.error(f"Failed to create remote directory: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error creating remote directory: {str(e)}")
            return False
    
    def deploy_file(self):
        """Deploy the crm agent.txt file to the remote server"""
        try:
            target_file_path = f"{self.target_path}{self.source_file}"
            
            cmd = [
                'scp',
                '-o', 'ConnectTimeout=10',
                self.source_file,
                f'{self.ssh_user}@{self.target_server}:{target_file_path}'
            ]
            
            if self.ssh_key_path and self.ssh_key_path != '~/.ssh/id_rsa':
                cmd.insert(1, '-i')
                cmd.insert(2, os.path.expanduser(self.ssh_key_path))
                
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                logger.info(f"Successfully deployed '{self.source_file}' to {self.target_server}:{target_file_path}")
                return True
            else:
                logger.error(f"File deployment failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error during file deployment: {str(e)}")
            return False
    
    def verify_deployment(self):
        """Verify that the file was successfully deployed"""
        try:
            cmd = [
                'ssh',
                f'{self.ssh_user}@{self.target_server}',
                f'ls -la {self.target_path}{self.source_file}'
            ]
            
            if self.ssh_key_path and self.ssh_key_path != '~/.ssh/id_rsa':
                cmd.insert(1, '-i')
                cmd.insert(2, os.path.expanduser(self.ssh_key_path))
                
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                logger.info(f"Deployment verification successful:")
                logger.info(result.stdout.strip())
                return True
            else:
                logger.error(f"Deployment verification failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error during deployment verification: {str(e)}")
            return False
    
    def run_deployment(self):
        """Execute the complete deployment process"""
        logger.info("Starting CRM Agent file deployment...")
        
        # Step 1: Validate prerequisites
        if not self.validate_prerequisites():
            logger.error("Prerequisites validation failed. Aborting deployment.")
            return False
        
        # Step 2: Test connection
        if not self.test_connection():
            logger.error("Connection test failed. Please check SSH configuration and credentials.")
            return False
        
        # Step 3: Create remote directory
        if not self.create_remote_directory():
            logger.error("Failed to prepare remote directory. Aborting deployment.")
            return False
        
        # Step 4: Deploy file
        if not self.deploy_file():
            logger.error("File deployment failed. Aborting.")
            return False
        
        # Step 5: Verify deployment
        if not self.verify_deployment():
            logger.error("Deployment verification failed.")
            return False
        
        logger.info("CRM Agent file deployment completed successfully!")
        return True

def main():
    """Main entry point"""
    print("CRM Agent Deployment Tool")
    print("=" * 30)
    
    deployer = CRMAgentDeployer()
    
    # Allow command line override of configuration
    if len(sys.argv) > 1:
        if sys.argv[1] == '--help' or sys.argv[1] == '-h':
            print("Usage: python deploy_crm_agent.py [options]")
            print("\nEnvironment variables:")
            print("  SSH_USER      - SSH username (default: root)")
            print("  SSH_KEY_PATH  - Path to SSH private key (default: ~/.ssh/id_rsa)")
            print("\nExample:")
            print("  SSH_USER=ubuntu SSH_KEY_PATH=~/.ssh/my_key python deploy_crm_agent.py")
            return
    
    success = deployer.run_deployment()
    
    if success:
        print("\n✅ Deployment completed successfully!")
        sys.exit(0)
    else:
        print("\n❌ Deployment failed. Check logs above for details.")
        sys.exit(1)

if __name__ == "__main__":
    main()