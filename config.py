#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Configuration management using YAML files
Loads configuration from /etc/app/config.yaml with fallback to local config
"""

import os
import yaml
from typing import Dict, Any, Optional, List


class ConfigManager:
    """Configuration manager for YAML-based settings"""
    
    def __init__(self, config_path: str = None):
        """Initialize configuration manager"""
        self.config_path = config_path or self._get_config_path()
        self.config = {}
        self.load_config()
    
    def _get_config_path(self) -> str:
        """Get configuration file path with fallback hierarchy"""
        # Primary path: /etc/app/config.yaml
        primary_path = "/etc/app/config.yaml"
        if os.path.exists(primary_path):
            return primary_path
        
        # Fallback: local config.yaml
        local_path = "config.yaml"
        if os.path.exists(local_path):
            return local_path
        
        # Default to primary path (will create if needed)
        return primary_path
    
    def load_config(self) -> bool:
        """Load configuration from YAML file"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    self.config = yaml.safe_load(f) or {}
                print(f"✅ Configuration loaded from: {self.config_path}")
                return True
            else:
                print(f"⚠️  Configuration file not found: {self.config_path}")
                print("Using default configuration")
                self.config = self._get_default_config()
                return False
        except Exception as e:
            print(f"❌ Error loading configuration: {e}")
            print("Using default configuration")
            self.config = self._get_default_config()
            return False
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'app': {
                'secret_key': 'your-secret-key-here-change-in-production',
                'debug': True,
                'host': '0.0.0.0',
                'port': 9000,
                'max_content_length': 16777216,  # 16MB
                'upload_folder': 'uploads',
                'allowed_extensions': ['png', 'jpg', 'jpeg', 'gif', 'bmp']
            },
            'database': {
                'type': 'mysql',
                'host': 'localhost',
                'port': 3306,
                'username': 'hunyuan3d',
                'password': 'your-database-password',
                'database': 'hunyuan3d',
                'charset': 'utf8mb4',
                'cleanup_days': 30
            },
            'api': {
                'openrouter': {
                    'base_url': 'https://openrouter.ai/api/v1',
                    'api_key': 'your-openrouter-api-key-here',
                    'model': 'google/gemini-2.5-flash-image-preview'
                },
                'tencentcloud': {
                    'secret_id': 'your-tencentcloud-secret-id-here',
                    'secret_key': 'your-tencentcloud-secret-key-here',
                    'region': 'ap-guangzhou',
                    'endpoint': 'ai3d.tencentcloudapi.com',
                    'version': '2025-05-13'
                }
            },
            'workflow': {
                'max_wait_time': 600,
                'check_interval': 10,
                'base_output_dir': 'test_output'
            },
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by dot-separated key"""
        keys = key.split('.')
        value = self.config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def set(self, key: str, value: Any) -> bool:
        """Set configuration value by dot-separated key"""
        keys = key.split('.')
        config = self.config
        
        try:
            # Navigate to parent dictionary
            for k in keys[:-1]:
                if k not in config:
                    config[k] = {}
                config = config[k]
            
            # Set the value
            config[keys[-1]] = value
            return True
        except Exception as e:
            print(f"Error setting configuration: {e}")
            return False
    
    def save_config(self, path: str = None) -> bool:
        """Save current configuration to YAML file"""
        save_path = path or self.config_path
        
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            
            with open(save_path, 'w', encoding='utf-8') as f:
                yaml.dump(self.config, f, default_flow_style=False, 
                         allow_unicode=True, indent=2)
            
            print(f"✅ Configuration saved to: {save_path}")
            return True
        except Exception as e:
            print(f"❌ Error saving configuration: {e}")
            return False
    
    def create_default_config_file(self, path: str = None) -> bool:
        """Create default configuration file"""
        save_path = path or self.config_path
        return self.save_config(save_path)
    
    def validate_config(self) -> Dict[str, List[str]]:
        """Validate configuration and return any issues"""
        issues = {
            'warnings': [],
            'errors': []
        }
        
        # Check required API keys
        if not self.get('api.openrouter.api_key') or self.get('api.openrouter.api_key') == 'your-openrouter-api-key-here':
            issues['warnings'].append('OpenRouter API key not configured')
        
        if not self.get('api.tencentcloud.secret_id') or self.get('api.tencentcloud.secret_id') == 'your-tencentcloud-secret-id-here':
            issues['warnings'].append('TencentCloud Secret ID not configured')
        
        if not self.get('api.tencentcloud.secret_key') or self.get('api.tencentcloud.secret_key') == 'your-tencentcloud-secret-key-here':
            issues['warnings'].append('TencentCloud Secret Key not configured')
        
        
        # Check database configuration
        if not self.get('database.username') or self.get('database.username') == 'hunyuan3d':
            issues['warnings'].append('Database username not configured')
        
        if not self.get('database.password') or self.get('database.password') == 'your-database-password':
            issues['warnings'].append('Database password not configured')
        
        if not self.get('database.database') or self.get('database.database') == 'hunyuan3d':
            issues['warnings'].append('Database name not configured')
        
        # Check secret key
        if not self.get('app.secret_key') or self.get('app.secret_key') == 'your-secret-key-here-change-in-production':
            issues['warnings'].append('Application secret key should be changed for production')
        
        # Check upload folder
        upload_folder = self.get('app.upload_folder', 'uploads')
        if not os.path.exists(upload_folder):
            try:
                os.makedirs(upload_folder, exist_ok=True)
            except Exception as e:
                issues['errors'].append(f'Cannot create upload folder: {e}')
        
        return issues


# Global configuration instance
config_manager = ConfigManager()


def get_config_value(key: str, default: Any = None) -> Any:
    """Convenience function to get configuration value"""
    return config_manager.get(key, default)


def create_sample_config_file(path: str = "/etc/app/config.yaml") -> bool:
    """Create sample configuration file"""
    return config_manager.create_default_config_file(path)
