#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Quick Setup Script for API Keys
Simple script to quickly configure API keys
"""

import os
import sys
from config import config_manager


def quick_setup():
    """Quick setup for API keys"""
    print("🚀 Hunyuan3D Quick Setup")
    print("=" * 30)
    print()
    
    # Check current configuration
    openrouter_key = config_manager.get('api.openrouter.api_key', '')
    tencent_id = config_manager.get('api.tencentcloud.secret_id', '')
    tencent_key = config_manager.get('api.tencentcloud.secret_key', '')
    app_secret = config_manager.get('app.secret_key', '')
    
    print("📋 Current Configuration Status:")
    print(f"   OpenRouter API Key: {'✅ Configured' if openrouter_key and openrouter_key != 'your-openrouter-api-key-here' else '❌ Not configured'}")
    print(f"   TencentCloud Secret ID: {'✅ Configured' if tencent_id and tencent_id != 'your-tencentcloud-secret-id-here' else '❌ Not configured'}")
    print(f"   TencentCloud Secret Key: {'✅ Configured' if tencent_key and tencent_key != 'your-tencentcloud-secret-key-here' else '❌ Not configured'}")
    print(f"   App Secret Key: {'✅ Configured' if app_secret and app_secret != 'your-secret-key-here-change-in-production' else '❌ Not configured'}")
    print()
    
    # Ask what to configure
    print("🔧 What would you like to configure?")
    print("1. OpenRouter API Key")
    print("2. TencentCloud API Keys")
    print("4. Database Configuration")
    print("5. Application Secret Key")
    print("6. All of the above")
    print("7. Just validate current config")
    
    choice = input("\nEnter your choice (1-7): ").strip()
    
    if choice == '1':
        configure_openrouter()
    elif choice == '2':
        configure_tencentcloud()
    elif choice == '3':
        configure_database()
    elif choice == '4':
        configure_app_secret()
    elif choice == '5':
        configure_all()
    elif choice == '6':
        validate_config()
    else:
        print("❌ Invalid choice")
        return False
    
    return True


def configure_openrouter():
    """Configure OpenRouter API key"""
    print("\n🔑 OpenRouter API Key Configuration")
    print("Get your key from: https://openrouter.ai/")
    print()
    
    api_key = input("Enter OpenRouter API Key: ").strip()
    if api_key:
        config_manager.set('api.openrouter.api_key', api_key)
        print("✅ OpenRouter API key configured")
    else:
        print("❌ API key is required")


def configure_tencentcloud():
    """Configure TencentCloud API keys"""
    print("\n🔑 TencentCloud API Keys Configuration")
    print("Get your keys from: https://console.cloud.tencent.com/cam/capi")
    print()
    
    secret_id = input("Enter TencentCloud Secret ID: ").strip()
    secret_key = input("Enter TencentCloud Secret Key: ").strip()
    
    if secret_id and secret_key:
        config_manager.set('api.tencentcloud.secret_id', secret_id)
        config_manager.set('api.tencentcloud.secret_key', secret_key)
        print("✅ TencentCloud API keys configured")
    else:
        print("❌ Both Secret ID and Secret Key are required")


def configure_database():
    """Configure database settings"""
    print("\n🔑 Database Configuration")
    print("Configure database connection settings")
    print()
    
    db_type = input("Enter database type (mysql/sqlite/postgresql, default: mysql): ").strip() or "mysql"
    config_manager.set('database.type', db_type)
    
    if db_type == 'mysql':
        host = input("Enter MySQL host (default: localhost): ").strip() or "localhost"
        port = input("Enter MySQL port (default: 3306): ").strip() or "3306"
        username = input("Enter MySQL username: ").strip()
        password = input("Enter MySQL password: ").strip()
        database = input("Enter MySQL database name: ").strip()
        charset = input("Enter MySQL charset (default: utf8mb4): ").strip() or "utf8mb4"
        
        if username and password and database:
            config_manager.set('database.host', host)
            config_manager.set('database.port', int(port))
            config_manager.set('database.username', username)
            config_manager.set('database.password', password)
            config_manager.set('database.database', database)
            config_manager.set('database.charset', charset)
            print("✅ MySQL database configuration completed")
        else:
            print("❌ Username, password, and database name are required")
    
    elif db_type == 'sqlite':
        path = input("Enter SQLite database path (default: app_data.db): ").strip() or "app_data.db"
        config_manager.set('database.path', path)
        print("✅ SQLite database configuration completed")
    
    elif db_type == 'postgresql':
        host = input("Enter PostgreSQL host (default: localhost): ").strip() or "localhost"
        port = input("Enter PostgreSQL port (default: 5432): ").strip() or "5432"
        username = input("Enter PostgreSQL username: ").strip()
        password = input("Enter PostgreSQL password: ").strip()
        database = input("Enter PostgreSQL database name: ").strip()
        
        if username and password and database:
            config_manager.set('database.host', host)
            config_manager.set('database.port', int(port))
            config_manager.set('database.username', username)
            config_manager.set('database.password', password)
            config_manager.set('database.database', database)
            print("✅ PostgreSQL database configuration completed")
        else:
            print("❌ Username, password, and database name are required")


def configure_app_secret():
    """Configure application secret key"""
    print("\n🔑 Application Secret Key Configuration")
    print("This is used for Flask session security")
    print()
    
    # Generate a secure key
    import secrets
    import string
    
    secret_key = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(32))
    print(f"Generated secret key: {secret_key}")
    
    config_manager.set('app.secret_key', secret_key)
    print("✅ Application secret key configured")


def configure_all():
    """Configure all settings"""
    print("\n🔧 Configuring all settings...")
    configure_openrouter()
    configure_tencentcloud()
    configure_database()
    configure_app_secret()


def validate_config():
    """Validate current configuration"""
    print("\n🔍 Validating Configuration")
    print("=" * 30)
    
    issues = config_manager.validate_config()
    
    if issues['warnings']:
        print("⚠️  Warnings:")
        for warning in issues['warnings']:
            print(f"   - {warning}")
    
    if issues['errors']:
        print("❌ Errors:")
        for error in issues['errors']:
            print(f"   - {error}")
        return False
    
    print("✅ Configuration is valid")
    return True


def save_and_test():
    """Save configuration and run tests"""
    print("\n💾 Saving Configuration")
    
    # Save to local config file
    if config_manager.save_config('config.yaml'):
        print("✅ Configuration saved to config.yaml")
    else:
        print("❌ Failed to save configuration")
        return False
    
    # Run basic test
    print("\n🧪 Running Basic Test")
    try:
        from database import db_manager
        stats = db_manager.get_database_stats()
        print(f"✅ Database test passed: {stats}")
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False
    
    print("\n🎉 Setup completed successfully!")
    print("\n📝 Next steps:")
    print("1. Start the application: python app.py")
    print("2. Open your browser to http://localhost:9000")
    print("3. Upload an image to test the system")
    
    return True


def main():
    """Main function"""
    try:
        if quick_setup():
            save_and_test()
        else:
            print("❌ Setup failed")
            return 1
    except KeyboardInterrupt:
        print("\n\n⚠️  Setup interrupted by user")
        return 1
    except Exception as e:
        print(f"❌ Setup error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
