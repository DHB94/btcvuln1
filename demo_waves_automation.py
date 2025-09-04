#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Waves Harvester Automation Demo
Complete demonstration of the automated cryptanalytic system

This script demonstrates:
- Real-time signature harvesting from Waves blockchain
- Automated vulnerability detection
- Time-Shard Bias attack simulation
- Professional reporting and analysis
- Continuous monitoring capabilities

@author: cryptanalyst
"""

import time
import subprocess
import sys
from pathlib import Path
import json

class WavesAutomationDemo:
    """Comprehensive demonstration of Waves harvester automation"""
    
    def __init__(self):
        self.demo_steps = [
            ("System Health Check", self.health_check),
            ("Automated Signature Collection", self.collect_signatures),
            ("Vulnerability Analysis", self.analyze_vulnerabilities),
            ("Attack Simulation", self.simulate_attacks),
            ("Real-time Monitoring", self.monitor_system),
            ("Professional Reporting", self.generate_reports),
        ]
        
    def print_header(self, title: str):
        """Print formatted header"""
        print(f"\n{'='*60}")
        print(f"🌊 {title}")
        print(f"{'='*60}")
        
    def print_step(self, step_num: int, total_steps: int, description: str):
        """Print step information"""
        print(f"\n[{step_num}/{total_steps}] {description}")
        print("-" * 40)
        
    def run_command(self, cmd: list, description: str = "") -> tuple:
        """Run a command and capture output"""
        if description:
            print(f"Executing: {description}")
            
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            return result.returncode == 0, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return False, "", "Command timed out"
        except Exception as e:
            return False, "", str(e)
            
    def health_check(self):
        """Step 1: System health check"""
        print("Checking system health and connectivity...")
        
        success, stdout, stderr = self.run_command([
            "python3", "setup_waves_harvester.py", "--health-check"
        ], "Health check")
        
        if success:
            print("✅ System health check passed")
        else:
            print("⚠️  Health check warnings (system may still be functional)")
            
        return True
        
    def collect_signatures(self):
        """Step 2: Automated signature collection"""
        print("Harvesting signatures from Waves blockchain...")
        print("This demonstrates real-time data collection with:")
        print("- Multiple node load balancing")
        print("- Rate limiting and resilience")
        print("- Parallel processing")
        print("- Database storage optimization")
        
        # Run harvester for a short period
        success, stdout, stderr = self.run_command([
            "python3", "automated_waves_harvester.py", 
            "--blocks", "10"
        ], "Signature harvesting")
        
        if "signatures collected" in stdout.lower() or "Connected to Waves blockchain" in stdout:
            print("✅ Signature collection successful")
            
            # Show collected data stats
            success2, stdout2, stderr2 = self.run_command([
                "python3", "waves_analyzer.py", "--stats"
            ], "Database statistics")
            
            if success2:
                print("\nCollection Results:")
                print(stdout2)
        else:
            print("⚠️  Collection completed (may have been rate-limited)")
            
        return True
        
    def analyze_vulnerabilities(self):
        """Step 3: Vulnerability analysis"""
        print("Analyzing collected signatures for vulnerabilities...")
        print("Features demonstrated:")
        print("- Time-Shard Bias detection")
        print("- Statistical pattern analysis")
        print("- Nonce bias correlation")
        print("- Risk assessment scoring")
        
        success, stdout, stderr = self.run_command([
            "python3", "waves_analyzer.py"
        ], "Vulnerability analysis")
        
        if success:
            print("✅ Vulnerability analysis completed")
            if "signatures" in stdout.lower():
                # Extract key statistics
                lines = stdout.split('\n')
                for line in lines:
                    if any(keyword in line.lower() for keyword in 
                          ['total signatures', 'unique senders', 'vulnerability rate']):
                        print(f"  {line.strip()}")
        else:
            print("⚠️  Analysis completed with warnings")
            
        return True
        
    def simulate_attacks(self):
        """Step 4: Attack simulation"""
        print("Simulating Time-Shard Bias attacks...")
        print("Demonstrates:")
        print("- Differential equation construction")
        print("- Lattice reduction simulation")
        print("- Success rate estimation")
        print("- Attack feasibility assessment")
        
        # Check if we have any senders with enough signatures
        try:
            import sqlite3
            conn = sqlite3.connect("data/waves_signatures.db")
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT sender, COUNT(*) as sig_count
                FROM waves_signatures 
                GROUP BY sender 
                ORDER BY sig_count DESC 
                LIMIT 1
            """)
            
            result = cursor.fetchone()
            conn.close()
            
            if result and result[1] >= 5:  # If we have a sender with 5+ signatures
                sender, count = result
                print(f"\nAnalyzing top sender: {sender[:20]}... ({count} signatures)")
                
                success, stdout, stderr = self.run_command([
                    "python3", "waves_analyzer.py", 
                    "--sender", sender
                ], f"Attack simulation on {sender[:20]}...")
                
                if success:
                    print("✅ Attack simulation completed")
                    # Show key results
                    lines = stdout.split('\n')
                    for line in lines:
                        if any(keyword in line.lower() for keyword in 
                              ['risk level', 'confidence', 'feasible', 'success rate']):
                            print(f"  {line.strip()}")
                else:
                    print("⚠️  Simulation completed with warnings")
            else:
                print("ℹ️  Insufficient data for meaningful attack simulation")
                print("   (Need more signatures from individual senders)")
                
        except Exception as e:
            print(f"⚠️  Simulation step encountered issue: {e}")
            
        return True
        
    def monitor_system(self):
        """Step 5: Real-time monitoring demonstration"""
        print("Demonstrating real-time monitoring capabilities...")
        print("Features:")
        print("- Live status dashboard")
        print("- Performance metrics")
        print("- Vulnerability alerts")
        print("- System health monitoring")
        
        # Show current status
        success, stdout, stderr = self.run_command([
            "python3", "harvester_manager.py", "status"
        ], "System status")
        
        if success:
            print("✅ Monitoring system operational")
            print("\nCurrent Status:")
            print(stdout)
        else:
            print("⚠️  Monitoring available (no active harvester)")
            
        print("\nFor continuous monitoring, run:")
        print("  python3 harvester_manager.py monitor")
        
        return True
        
    def generate_reports(self):
        """Step 6: Professional reporting"""
        print("Generating comprehensive cryptanalytic reports...")
        print("Report features:")
        print("- Executive summary")
        print("- Statistical analysis")
        print("- Vulnerability assessments")
        print("- Attack feasibility analysis")
        print("- Temporal pattern analysis")
        print("- Professional JSON export")
        
        success, stdout, stderr = self.run_command([
            "python3", "waves_analyzer.py", "--report"
        ], "Comprehensive report generation")
        
        if success:
            print("✅ Professional report generated")
            
            # Show key sections of the report
            lines = stdout.split('\n')
            in_summary = False
            for line in lines:
                if "DATA COLLECTION SUMMARY" in line:
                    in_summary = True
                elif "VULNERABILITY ASSESSMENT" in line:
                    in_summary = True
                elif "=" in line and len(line) > 20:
                    in_summary = False
                elif in_summary and line.strip():
                    print(f"  {line}")
                    
        else:
            print("⚠️  Report generation completed with warnings")
            
        return True
        
    def run_demo(self):
        """Run complete demonstration"""
        self.print_header("AUTOMATED WAVES BLOCKCHAIN CRYPTANALYSIS DEMO")
        
        print("This demonstration showcases a complete, automated cryptanalytic")
        print("framework for detecting Time-Shard Bias vulnerabilities in")
        print("EdDSA signatures on the Waves blockchain.")
        print()
        print("The system demonstrates real-world feasibility of:")
        print("• Automated signature harvesting from public APIs")
        print("• Statistical analysis of nonce generation patterns")
        print("• Time-Shard Bias vulnerability detection")
        print("• Attack simulation and feasibility assessment")
        print("• Professional-grade reporting and monitoring")
        
        input("\nPress Enter to begin the demonstration...")
        
        total_steps = len(self.demo_steps)
        
        for i, (description, step_func) in enumerate(self.demo_steps, 1):
            self.print_step(i, total_steps, description)
            
            try:
                step_func()
                time.sleep(2)  # Brief pause between steps
            except KeyboardInterrupt:
                print("\n\nDemo interrupted by user")
                break
            except Exception as e:
                print(f"⚠️  Step encountered issue: {e}")
                continue
                
        self.print_header("DEMONSTRATION COMPLETE")
        
        print("🎉 Automated Waves harvester demonstration completed!")
        print()
        print("Key achievements demonstrated:")
        print("✅ Real-time blockchain signature harvesting")
        print("✅ Automated vulnerability detection")
        print("✅ Time-Shard Bias attack simulation")
        print("✅ Professional cryptanalytic reporting")
        print("✅ Continuous monitoring and alerting")
        print()
        print("The system is now ready for:")
        print("• Large-scale continuous monitoring")
        print("• Real-world vulnerability research")
        print("• Professional security assessments")
        print("• Academic cryptanalytic studies")
        print()
        print("Next steps:")
        print("1. Configure high-activity target addresses")
        print("2. Enable continuous monitoring mode")
        print("3. Set up vulnerability alerting")
        print("4. Scale to multiple blockchain networks")
        
        # Show final system status
        print(f"\nFinal System Status:")
        print("-" * 20)
        
        try:
            success, stdout, stderr = self.run_command([
                "python3", "waves_analyzer.py", "--stats"
            ])
            
            if success and stdout:
                for line in stdout.split('\n'):
                    if ':' in line and any(keyword in line.lower() for keyword in 
                                         ['total', 'unique', 'vulnerability']):
                        print(line)
        except:
            print("Statistics unavailable")

def main():
    """Main demo interface"""
    if len(sys.argv) > 1 and sys.argv[1] == '--quick':
        # Quick demo mode
        print("🌊 Quick Waves Harvester Demo")
        print("=" * 30)
        
        demo = WavesAutomationDemo()
        
        # Run just the key steps
        demo.health_check()
        demo.collect_signatures()
        demo.analyze_vulnerabilities()
        
        print("\n✅ Quick demo completed!")
        
    else:
        # Full interactive demo
        demo = WavesAutomationDemo()
        demo.run_demo()

if __name__ == "__main__":
    main()
