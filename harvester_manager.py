#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Waves Harvester Configuration and Management Script
Professional cryptanalytic automation control interface

Features:
- Configuration management
- Service control (start/stop/restart)
- Real-time monitoring and dashboards
- Performance optimization
- Database management and analysis
- Automated reporting

@author: cryptanalyst
"""

import json
import sqlite3
import time
import threading
import subprocess
import signal
import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from pathlib import Path
import argparse

class WavesHarvesterConfig:
    """Configuration management for Waves harvester"""
    
    def __init__(self, config_path: str = "harvester_config.json"):
        self.config_path = config_path
        self.default_config = {
            "harvester": {
                "T": 20000,
                "harvest_interval": 30,
                "blocks_per_harvest": 10,
                "worker_threads": 4,
                "analysis_threads": 2,
                "max_queue_size": 1000,
                "vulnerability_threshold": 30,
                "continuous_mode": True,
                "enable_real_attacks": False
            },
            "network": {
                "node_urls": [
                    "https://nodes.wavesnodes.com",
                    "https://nodes-testnet.wavesnodes.com",
                    "https://node.waves.exchange",
                    "https://wavesnode1.wavesnodes.com"
                ],
                "request_timeout": 10,
                "rate_limit_ms": 100,
                "max_retries": 3,
                "health_check_interval": 300
            },
            "targets": {
                "high_activity_addresses": [
                    "3PEktVux2RhchSN63DjX1VW7AggTnbWkVzT",
                    "3PQ8bp1aoqHQo3icNqFv6VM36V1jzPeaUWv",
                    "3PHrJBqovVBZgVgLUKh4TMj5wjC1wS6iHY9",
                    "3P8pGyzZL9AUuFs9YRYPDV3vm73T48ptZxs"
                ],
                "monitor_new_addresses": True,
                "min_activity_threshold": 50
            },
            "alerts": {
                "alert_on_vulnerability": True,
                "email_alerts": False,
                "webhook_url": "",
                "slack_webhook": "",
                "alert_threshold": 0.8
            },
            "database": {
                "path": "waves_signatures_auto.db",
                "backup_interval": 3600,
                "backup_retention_days": 30,
                "vacuum_interval": 86400
            },
            "logging": {
                "level": "INFO",
                "file": "waves_harvester.log",
                "max_size_mb": 100,
                "backup_count": 5
            }
        }
        
        self.load_config()
        
    def load_config(self):
        """Load configuration from file or create default"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    self.config = json.load(f)
                    
                # Merge with defaults for new options
                self._merge_config(self.default_config, self.config)
            else:
                self.config = self.default_config.copy()
                self.save_config()
                
        except Exception as e:
            print(f"Error loading config: {e}")
            self.config = self.default_config.copy()
            
    def _merge_config(self, default: Dict, user: Dict):
        """Recursively merge user config with defaults"""
        for key, value in default.items():
            if key not in user:
                user[key] = value
            elif isinstance(value, dict) and isinstance(user[key], dict):
                self._merge_config(value, user[key])
                
    def save_config(self):
        """Save configuration to file"""
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
        except Exception as e:
            print(f"Error saving config: {e}")
            
    def get(self, section: str, key: str = None):
        """Get configuration value"""
        if key is None:
            return self.config.get(section, {})
        return self.config.get(section, {}).get(key)
        
    def set(self, section: str, key: str, value):
        """Set configuration value"""
        if section not in self.config:
            self.config[section] = {}
        self.config[section][key] = value
        self.save_config()

class WavesHarvesterManager:
    """Manager for Waves harvester service"""
    
    def __init__(self, config: WavesHarvesterConfig):
        self.config = config
        self.harvester_process = None
        self.monitoring_thread = None
        self.running = False
        
    def start_harvester(self, detached: bool = False):
        """Start the harvester process"""
        if self.is_running():
            print("Harvester is already running")
            return False
            
        print("Starting Waves harvester...")
        
        # Build command
        cmd = [
            sys.executable, 
            "automated_waves_harvester.py",
            "--continuous" if self.config.get("harvester", "continuous_mode") else "",
            "--blocks", str(self.config.get("harvester", "blocks_per_harvest")),
            "--workers", str(self.config.get("harvester", "worker_threads")),
            "--interval", str(self.config.get("harvester", "harvest_interval")),
            "--db", self.config.get("database", "path")
        ]
        
        # Remove empty strings
        cmd = [arg for arg in cmd if arg]
        
        try:
            if detached:
                # Start as daemon process
                self.harvester_process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    preexec_fn=os.setsid
                )
            else:
                # Start with output
                self.harvester_process = subprocess.Popen(cmd)
                
            print(f"Harvester started with PID: {self.harvester_process.pid}")
            
            # Save PID for management
            with open("harvester.pid", "w") as f:
                f.write(str(self.harvester_process.pid))
                
            return True
            
        except Exception as e:
            print(f"Error starting harvester: {e}")
            return False
            
    def stop_harvester(self):
        """Stop the harvester process"""
        if not self.is_running():
            print("Harvester is not running")
            return False
            
        print("Stopping Waves harvester...")
        
        try:
            if self.harvester_process:
                # Send SIGTERM for graceful shutdown
                self.harvester_process.terminate()
                
                # Wait for graceful shutdown
                try:
                    self.harvester_process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    # Force kill if needed
                    print("Force killing harvester process...")
                    self.harvester_process.kill()
                    self.harvester_process.wait()
                    
                self.harvester_process = None
                
            # Clean up PID file
            if os.path.exists("harvester.pid"):
                os.remove("harvester.pid")
                
            print("Harvester stopped")
            return True
            
        except Exception as e:
            print(f"Error stopping harvester: {e}")
            return False
            
    def restart_harvester(self):
        """Restart the harvester process"""
        print("Restarting Waves harvester...")
        self.stop_harvester()
        time.sleep(2)
        return self.start_harvester()
        
    def is_running(self) -> bool:
        """Check if harvester is running"""
        if self.harvester_process:
            return self.harvester_process.poll() is None
            
        # Check PID file
        if os.path.exists("harvester.pid"):
            try:
                with open("harvester.pid", "r") as f:
                    pid = int(f.read().strip())
                    
                # Check if process exists
                try:
                    os.kill(pid, 0)
                    return True
                except OSError:
                    # Process doesn't exist, clean up PID file
                    os.remove("harvester.pid")
                    return False
                    
            except (ValueError, FileNotFoundError):
                return False
                
        return False
        
    def get_status(self) -> Dict:
        """Get harvester status and statistics"""
        status = {
            'running': self.is_running(),
            'uptime': 0,
            'pid': None,
            'stats': {}
        }
        
        if self.is_running():
            try:
                with open("harvester.pid", "r") as f:
                    status['pid'] = int(f.read().strip())
            except:
                pass
                
        # Get database statistics
        db_path = self.config.get("database", "path")
        if os.path.exists(db_path):
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                # Get counts
                cursor.execute("SELECT COUNT(*) FROM waves_signatures")
                total_signatures = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(DISTINCT sender) FROM waves_signatures")
                unique_senders = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM waves_signatures WHERE vulnerable = 1")
                vulnerable_signatures = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM vulnerability_analysis WHERE attack_feasible = 1")
                feasible_attacks = cursor.fetchone()[0]
                
                # Get latest stats
                cursor.execute("""
                    SELECT blocks_processed, transactions_processed, signatures_collected
                    FROM harvester_stats 
                    ORDER BY timestamp DESC LIMIT 1
                """)
                latest_stats = cursor.fetchone()
                
                status['stats'] = {
                    'total_signatures': total_signatures,
                    'unique_senders': unique_senders,
                    'vulnerable_signatures': vulnerable_signatures,
                    'feasible_attacks': feasible_attacks,
                    'blocks_processed': latest_stats[0] if latest_stats else 0,
                    'transactions_processed': latest_stats[1] if latest_stats else 0,
                    'signatures_collected': latest_stats[2] if latest_stats else 0
                }
                
                conn.close()
                
            except Exception as e:
                status['stats_error'] = str(e)
                
        return status

class HarvesterDashboard:
    """Real-time dashboard for harvester monitoring"""
    
    def __init__(self, config: WavesHarvesterConfig):
        self.config = config
        self.running = False
        
    def start_monitoring(self):
        """Start real-time monitoring"""
        self.running = True
        
        try:
            while self.running:
                self.clear_screen()
                self.print_dashboard()
                time.sleep(5)  # Update every 5 seconds
                
        except KeyboardInterrupt:
            self.running = False
            
    def clear_screen(self):
        """Clear terminal screen"""
        os.system('clear' if os.name == 'posix' else 'cls')
        
    def print_dashboard(self):
        """Print real-time dashboard"""
        print("🌊 Waves Blockchain Cryptanalytic Harvester Dashboard")
        print("=" * 60)
        print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Get current status
        manager = WavesHarvesterManager(self.config)
        status = manager.get_status()
        
        # Service Status
        print("📊 Service Status")
        print("-" * 20)
        if status['running']:
            print("🟢 Status: RUNNING")
            print(f"🔍 PID: {status['pid']}")
        else:
            print("🔴 Status: STOPPED")
        print()
        
        # Statistics
        if 'stats' in status:
            stats = status['stats']
            print("📈 Collection Statistics")
            print("-" * 25)
            print(f"Total Signatures: {stats.get('total_signatures', 0):,}")
            print(f"Unique Senders: {stats.get('unique_senders', 0):,}")
            print(f"Blocks Processed: {stats.get('blocks_processed', 0):,}")
            print(f"Transactions: {stats.get('transactions_processed', 0):,}")
            print()
            
            print("🚨 Vulnerability Analysis")
            print("-" * 26)
            print(f"Vulnerable Signatures: {stats.get('vulnerable_signatures', 0):,}")
            print(f"Feasible Attacks: {stats.get('feasible_attacks', 0):,}")
            
            vuln_rate = 0
            if stats.get('total_signatures', 0) > 0:
                vuln_rate = (stats.get('vulnerable_signatures', 0) / 
                           stats.get('total_signatures', 1)) * 100
            print(f"Vulnerability Rate: {vuln_rate:.2f}%")
            print()
            
        # Recent Activity
        self.print_recent_activity()
        
        # System Resources
        self.print_system_info()
        
        print("\nPress Ctrl+C to exit monitoring")
        
    def print_recent_activity(self):
        """Print recent harvester activity"""
        print("⏱️  Recent Activity")
        print("-" * 18)
        
        db_path = self.config.get("database", "path")
        if os.path.exists(db_path):
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                # Recent signatures
                cursor.execute("""
                    SELECT sender, timestamp, vulnerable 
                    FROM waves_signatures 
                    ORDER BY timestamp DESC LIMIT 5
                """)
                
                recent = cursor.fetchall()
                
                for sender, timestamp, vulnerable in recent:
                    dt = datetime.fromtimestamp(timestamp / 1000)
                    vuln_icon = "🚨" if vulnerable else "✅"
                    print(f"{vuln_icon} {dt.strftime('%H:%M:%S')} - {sender[:20]}...")
                    
                conn.close()
                
            except Exception as e:
                print(f"Error accessing database: {e}")
        else:
            print("No database found")
            
        print()
        
    def print_system_info(self):
        """Print system information"""
        print("💻 System Info")
        print("-" * 14)
        
        try:
            import psutil
            
            # CPU and Memory
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            
            print(f"CPU Usage: {cpu_percent:.1f}%")
            print(f"Memory Usage: {memory.percent:.1f}%")
            print(f"Available Memory: {memory.available / (1024**3):.1f} GB")
            
        except ImportError:
            print("Install psutil for system monitoring")
            
        # Database size
        db_path = self.config.get("database", "path")
        if os.path.exists(db_path):
            size_mb = os.path.getsize(db_path) / (1024 * 1024)
            print(f"Database Size: {size_mb:.1f} MB")

def main():
    """Main management interface"""
    parser = argparse.ArgumentParser(description='Waves Harvester Management')
    parser.add_argument('command', choices=['start', 'stop', 'restart', 'status', 'monitor', 'config'], 
                       help='Management command')
    parser.add_argument('--detached', action='store_true', help='Start in background')
    parser.add_argument('--config-file', default='harvester_config.json', help='Configuration file path')
    
    args = parser.parse_args()
    
    # Load configuration
    config = WavesHarvesterConfig(args.config_file)
    manager = WavesHarvesterManager(config)
    
    if args.command == 'start':
        if manager.start_harvester(detached=args.detached):
            print("✅ Harvester started successfully")
        else:
            print("❌ Failed to start harvester")
            sys.exit(1)
            
    elif args.command == 'stop':
        if manager.stop_harvester():
            print("✅ Harvester stopped successfully")
        else:
            print("❌ Failed to stop harvester")
            sys.exit(1)
            
    elif args.command == 'restart':
        if manager.restart_harvester():
            print("✅ Harvester restarted successfully")
        else:
            print("❌ Failed to restart harvester")
            sys.exit(1)
            
    elif args.command == 'status':
        status = manager.get_status()
        
        print("Waves Harvester Status")
        print("=" * 25)
        
        if status['running']:
            print("🟢 Status: RUNNING")
            print(f"🔍 PID: {status['pid']}")
        else:
            print("🔴 Status: STOPPED")
            
        if 'stats' in status:
            print(f"\nStatistics:")
            for key, value in status['stats'].items():
                print(f"  {key}: {value:,}")
                
    elif args.command == 'monitor':
        dashboard = HarvesterDashboard(config)
        print("Starting real-time monitoring...")
        print("Press Ctrl+C to exit")
        time.sleep(1)
        dashboard.start_monitoring()
        
    elif args.command == 'config':
        print("Current Configuration:")
        print("=" * 22)
        print(json.dumps(config.config, indent=2))
        
        # Interactive config editing
        while True:
            print("\nConfiguration Options:")
            print("1. Edit harvester settings")
            print("2. Edit network settings")
            print("3. Edit alert settings")
            print("4. Save and exit")
            print("5. Exit without saving")
            
            choice = input("\nSelect option (1-5): ").strip()
            
            if choice == '1':
                # Edit harvester settings
                current = config.get('harvester')
                print("\nCurrent harvester settings:")
                for key, value in current.items():
                    print(f"  {key}: {value}")
                    
            elif choice == '4':
                config.save_config()
                print("✅ Configuration saved")
                break
                
            elif choice == '5':
                break
                
            else:
                print("Invalid option")

if __name__ == "__main__":
    main()
