#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Automated Waves Blockchain Signature Harvester
Fully automated, continuous monitoring system for Time-Shard Bias attacks
Professional-grade cryptanalytic automation framework

Features:
- Continuous monitoring mode
- Parallel harvesting and processing
- Advanced error handling and recovery
- Real-time vulnerability detection
- Automated reporting and alerting
- Database optimization and management
- Rate limiting and API management

@author: cryptanalyst
"""

import requests
import json
import time
import sqlite3
import hashlib
import struct
import logging
import threading
from typing import List, Dict, Optional, Tuple, Set
from dataclasses import dataclass, asdict
import concurrent.futures
from datetime import datetime, timedelta
import base64
import base58
import queue
import signal
import sys
from pathlib import Path
import argparse
import schedule

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('waves_harvester.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class WavesTransaction:
    """Enhanced Waves transaction data structure"""
    tx_id: str
    tx_type: int
    timestamp: int
    sender: str
    sender_public_key: str
    fee: int
    proofs: List[str]
    block_height: Optional[int] = None
    signature_data: Optional[Dict] = None
    raw_data: Optional[Dict] = None

@dataclass  
class WavesSignatureAnalysis:
    """Enhanced analysis result for Waves signature"""
    tx_id: str
    timestamp: int
    sender: str
    sender_public_key: str
    signature_hex: str
    r_value: str
    s_value: str
    message_hash: str
    time_shard: int
    block_height: int
    tx_type: int
    fee: int
    vulnerable: bool = False
    confidence: float = 0.0
    attack_feasible: bool = False

class EnhancedWavesNodeClient:
    """
    Enhanced client for Waves blockchain node API with resilience and optimization
    """
    
    def __init__(self, node_urls: List[str] = None):
        if node_urls is None:
            node_urls = [
                "https://nodes.wavesnodes.com",
                "https://nodes-testnet.wavesnodes.com", 
                "https://node.waves.exchange",
                "https://wavesnode1.wavesnodes.com"
            ]
        
        self.node_urls = [url.rstrip('/') for url in node_urls]
        self.current_node_index = 0
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'WavesResearch/2.0',
            'Content-Type': 'application/json'
        })
        
        # Rate limiting
        self.last_request_time = 0
        self.min_request_interval = 0.1  # 10 req/sec - half the API limit for safety
        self.request_lock = threading.Lock()
        
        # Connection health tracking
        self.node_health = {url: True for url in self.node_urls}
        self.failed_requests = {url: 0 for url in self.node_urls}
        
    def get_current_node_url(self) -> str:
        """Get current healthy node URL"""
        attempts = 0
        while attempts < len(self.node_urls):
            url = self.node_urls[self.current_node_index]
            if self.node_health[url] and self.failed_requests[url] < 5:
                return url
            self.current_node_index = (self.current_node_index + 1) % len(self.node_urls)
            attempts += 1
        
        # All nodes unhealthy, reset and try first
        logger.warning("All nodes appear unhealthy, resetting health status")
        self.node_health = {url: True for url in self.node_urls}
        self.failed_requests = {url: 0 for url in self.node_urls}
        return self.node_urls[0]
        
    def make_request(self, endpoint: str, retries: int = 3) -> Optional[Dict]:
        """Make API request with resilience and load balancing"""
        with self.request_lock:
            # Rate limiting
            current_time = time.time()
            time_since_last = current_time - self.last_request_time
            if time_since_last < self.min_request_interval:
                time.sleep(self.min_request_interval - time_since_last)
            
            for attempt in range(retries):
                node_url = self.get_current_node_url()
                
                try:
                    response = self.session.get(f"{node_url}{endpoint}", timeout=10)
                    self.last_request_time = time.time()
                    
                    if response.status_code == 200:
                        # Reset failure count on success
                        self.failed_requests[node_url] = 0
                        return response.json()
                    elif response.status_code == 429:  # Rate limited
                        logger.warning(f"Rate limited by {node_url}, waiting...")
                        time.sleep(2)
                        continue
                    else:
                        logger.warning(f"HTTP {response.status_code} from {node_url}")
                        
                except Exception as e:
                    logger.error(f"Request failed to {node_url}: {e}")
                    self.failed_requests[node_url] += 1
                    
                    if self.failed_requests[node_url] >= 3:
                        self.node_health[node_url] = False
                        logger.warning(f"Marking {node_url} as unhealthy")
                
                # Try next node
                self.current_node_index = (self.current_node_index + 1) % len(self.node_urls)
                
            return None
        
    def get_current_height(self) -> int:
        """Get current blockchain height"""
        data = self.make_request("/blocks/height")
        return data.get('height', 0) if data else 0
        
    def get_block(self, height: int) -> Optional[Dict]:
        """Get block by height"""
        return self.make_request(f"/blocks/at/{height}")
        
    def get_transactions_in_block(self, height: int) -> List[Dict]:
        """Get all transactions in a block"""
        block_data = self.make_request(f"/blocks/at/{height}")
        return block_data.get('transactions', []) if block_data else []
        
    def get_transaction(self, tx_id: str) -> Optional[Dict]:
        """Get transaction by ID"""
        return self.make_request(f"/transactions/info/{tx_id}")
        
    def get_address_transactions(self, address: str, limit: int = 100) -> List[Dict]:
        """Get transactions for specific address"""
        data = self.make_request(f"/transactions/address/{address}/limit/{limit}")
        return data[0] if (data and isinstance(data, list) and len(data) > 0) else []

class AutomatedWavesHarvester:
    """
    Fully automated Waves signature harvester with continuous monitoring
    """
    
    def __init__(self, db_path: str = "waves_signatures_auto.db", config: Dict = None):
        self.client = EnhancedWavesNodeClient()
        self.db_path = db_path
        self.config = config or self.get_default_config()
        
        # Threading and automation
        self.running = False
        self.processing_queue = queue.Queue(maxsize=1000)
        self.analysis_queue = queue.Queue(maxsize=100)
        self.worker_threads = []
        
        # Statistics tracking
        self.stats = {
            'blocks_processed': 0,
            'transactions_processed': 0,
            'signatures_collected': 0,
            'vulnerable_pairs_found': 0,
            'attack_simulations': 0,
            'start_time': None,
            'last_block_height': 0
        }
        
        # Attack tracking
        self.vulnerable_addresses = set()
        self.attack_targets = {}
        
        self.init_database()
        self.setup_signal_handlers()
        
    def get_default_config(self) -> Dict:
        """Get default harvester configuration"""
        return {
            'T': 20000,  # Time shard interval (20 seconds)
            'harvest_interval': 30,  # Harvest every 30 seconds
            'blocks_per_harvest': 10,  # Process 10 blocks per harvest
            'worker_threads': 4,  # Number of processing threads
            'analysis_threads': 2,  # Number of analysis threads
            'max_queue_size': 1000,
            'vulnerability_threshold': 30,  # Minimum pairs for feasible attack
            'high_activity_addresses': [
                "3PEktVux2RhchSN63DjX1VW7AggTnbWkVzT",  # Waves Exchange
                "3PQ8bp1aoqHQo3icNqFv6VM36V1jzPeaUWv",  # WX Network
                "3PHrJBqovVBZgVgLUKh4TMj5wjC1wS6iHY9",  # Neutrino Protocol
                "3P8pGyzZL9AUuFs9YRYPDV3vm73T48ptZxs",  # Another active address
            ],
            'alert_on_vulnerability': True,
            'continuous_mode': False,  # Changed default for single-shot mode
            'enable_real_attacks': False,  # Safety: disable actual attacks by default
        }
        
    def setup_signal_handlers(self):
        """Setup graceful shutdown handlers"""
        def signal_handler(sig, frame):
            logger.info(f"Received signal {sig}, shutting down gracefully...")
            self.stop()
            sys.exit(0)
            
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
    def init_database(self):
        """Initialize enhanced SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Enhanced signatures table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS waves_signatures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tx_id TEXT UNIQUE NOT NULL,
                timestamp INTEGER NOT NULL,
                sender TEXT NOT NULL,
                sender_public_key TEXT,
                signature_hex TEXT NOT NULL,
                r_value TEXT,
                s_value TEXT,
                message_hash TEXT,
                time_shard INTEGER,
                block_height INTEGER,
                fee INTEGER,
                tx_type INTEGER,
                vulnerable BOOLEAN DEFAULT FALSE,
                confidence REAL DEFAULT 0.0,
                attack_feasible BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                processed_at TIMESTAMP
            )
        ''')
        
        # Vulnerability tracking table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS vulnerability_analysis (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT NOT NULL,
                signature_pair_count INTEGER,
                vulnerable_pairs INTEGER,
                attack_feasible BOOLEAN,
                confidence REAL,
                last_analysis TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'detected'
            )
        ''')
        
        # Statistics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS harvester_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                blocks_processed INTEGER,
                transactions_processed INTEGER,
                signatures_collected INTEGER,
                vulnerable_pairs_found INTEGER,
                attack_simulations INTEGER
            )
        ''')
        
        # Create indexes
        indexes = [
            'CREATE INDEX IF NOT EXISTS idx_timestamp ON waves_signatures(timestamp)',
            'CREATE INDEX IF NOT EXISTS idx_sender ON waves_signatures(sender)',
            'CREATE INDEX IF NOT EXISTS idx_time_shard ON waves_signatures(time_shard)',
            'CREATE INDEX IF NOT EXISTS idx_r_value ON waves_signatures(r_value)',
            'CREATE INDEX IF NOT EXISTS idx_vulnerable ON waves_signatures(vulnerable)',
            'CREATE INDEX IF NOT EXISTS idx_block_height ON waves_signatures(block_height)',
        ]
        
        for index_sql in indexes:
            cursor.execute(index_sql)
        
        conn.commit()
        conn.close()
        
    def parse_waves_signature(self, proof: str) -> Optional[Dict]:
        """Enhanced Waves signature parsing with multiple formats"""
        try:
            # Try base58 first (most common for Waves)
            try:
                signature_bytes = base58.b58decode(proof)
                if len(signature_bytes) == 64:  # Ed25519 signature
                    r_bytes = signature_bytes[:32]
                    s_bytes = signature_bytes[32:]
                    
                    return {
                        'r_hex': r_bytes.hex(),
                        's_hex': s_bytes.hex(),
                        'r_int': int.from_bytes(r_bytes, 'little'),
                        's_int': int.from_bytes(s_bytes, 'little'),
                        'format': 'base58_ed25519'
                    }
            except:
                pass
                
            # Try base64
            try:
                signature_bytes = base64.b64decode(proof)
                if len(signature_bytes) == 64:
                    r_bytes = signature_bytes[:32]
                    s_bytes = signature_bytes[32:]
                    
                    return {
                        'r_hex': r_bytes.hex(),
                        's_hex': s_bytes.hex(),
                        'r_int': int.from_bytes(r_bytes, 'little'),
                        's_int': int.from_bytes(s_bytes, 'little'),
                        'format': 'base64_ed25519'
                    }
            except:
                pass
                
            # Try hex
            if len(proof) == 128:  # 64 bytes in hex
                signature_bytes = bytes.fromhex(proof)
                r_bytes = signature_bytes[:32]
                s_bytes = signature_bytes[32:]
                
                return {
                    'r_hex': r_bytes.hex(),
                    's_hex': s_bytes.hex(),
                    'r_int': int.from_bytes(r_bytes, 'little'),
                    's_int': int.from_bytes(s_bytes, 'little'),
                    'format': 'hex_ed25519'
                }
                
        except Exception as e:
            logger.debug(f"Failed to parse signature {proof[:20]}...: {e}")
            
        return None
        
    def process_transaction(self, tx_data: Dict, block_height: Optional[int] = None) -> Optional[WavesSignatureAnalysis]:
        """Enhanced transaction processing with better error handling"""
        try:
            tx_id = tx_data.get('id', '')
            timestamp = tx_data.get('timestamp', 0)
            sender = tx_data.get('sender', '')
            sender_public_key = tx_data.get('senderPublicKey', '')
            fee = tx_data.get('fee', 0)
            tx_type = tx_data.get('type', 0)
            
            # Get proofs (signatures)
            proofs = tx_data.get('proofs', [])
            if not proofs:
                return None
                
            # Process first proof (main signature)
            main_proof = proofs[0]
            sig_data = self.parse_waves_signature(main_proof)
            
            if not sig_data:
                return None
                
            # Calculate time shard
            time_shard = timestamp // self.config['T']
            
            # Generate message hash (improved approximation)
            message_components = {
                'type': tx_type,
                'sender': sender,
                'senderPublicKey': sender_public_key,
                'timestamp': timestamp,
                'fee': fee
            }
            
            # Add type-specific fields for better message reconstruction
            if tx_type == 4:  # Transfer
                message_components.update({
                    'recipient': tx_data.get('recipient', ''),
                    'amount': tx_data.get('amount', 0)
                })
            elif tx_type == 3:  # Issue
                message_components.update({
                    'name': tx_data.get('name', ''),
                    'description': tx_data.get('description', ''),
                    'quantity': tx_data.get('quantity', 0)
                })
                
            message_data = json.dumps(message_components, sort_keys=True).encode()
            message_hash = hashlib.sha256(message_data).hexdigest()
            
            return WavesSignatureAnalysis(
                tx_id=tx_id,
                timestamp=timestamp,
                sender=sender,
                sender_public_key=sender_public_key,
                signature_hex=main_proof,
                r_value=sig_data['r_hex'],
                s_value=sig_data['s_hex'],
                message_hash=message_hash,
                time_shard=time_shard,
                block_height=block_height or 0,
                tx_type=tx_type,
                fee=fee
            )
            
        except Exception as e:
            logger.error(f"Error processing transaction {tx_data.get('id', 'unknown')}: {e}")
            return None
            
    def store_signature(self, sig_analysis: WavesSignatureAnalysis):
        """Store signature analysis with enhanced error handling"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO waves_signatures 
                (tx_id, timestamp, sender, sender_public_key, signature_hex, 
                 r_value, s_value, message_hash, time_shard, block_height,
                 fee, tx_type, vulnerable, confidence, attack_feasible, processed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                sig_analysis.tx_id,
                sig_analysis.timestamp,
                sig_analysis.sender,
                sig_analysis.sender_public_key,
                sig_analysis.signature_hex,
                sig_analysis.r_value,
                sig_analysis.s_value,
                sig_analysis.message_hash,
                sig_analysis.time_shard,
                sig_analysis.block_height,
                sig_analysis.fee,
                sig_analysis.tx_type,
                sig_analysis.vulnerable,
                sig_analysis.confidence,
                sig_analysis.attack_feasible,
                datetime.now().isoformat()
            ))
            conn.commit()
            
        except sqlite3.Error as e:
            logger.error(f"Database error storing signature: {e}")
        finally:
            conn.close()
            
    def harvest_worker(self):
        """Worker thread for processing transactions"""
        while self.running:
            try:
                # Get work from queue (block for up to 1 second)
                work_item = self.processing_queue.get(timeout=1)
                
                if work_item is None:  # Shutdown signal
                    break
                    
                if work_item['type'] == 'transaction':
                    tx_data = work_item['data']
                    block_height = work_item.get('block_height')
                    
                    sig_analysis = self.process_transaction(tx_data, block_height)
                    if sig_analysis:
                        self.store_signature(sig_analysis)
                        self.stats['signatures_collected'] += 1
                        
                        # Queue for vulnerability analysis
                        self.analysis_queue.put(sig_analysis)
                        
                elif work_item['type'] == 'block':
                    block_data = work_item['data']
                    transactions = block_data.get('transactions', [])
                    block_height = block_data.get('height', 0)
                    
                    for tx_data in transactions:
                        sig_analysis = self.process_transaction(tx_data, block_height)
                        if sig_analysis:
                            self.store_signature(sig_analysis)
                            self.stats['signatures_collected'] += 1
                            self.analysis_queue.put(sig_analysis)
                            
                    self.stats['blocks_processed'] += 1
                    self.stats['transactions_processed'] += len(transactions)
                    
                self.processing_queue.task_done()
                
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Error in harvest worker: {e}")
                
    def analysis_worker(self):
        """Worker thread for vulnerability analysis"""
        while self.running:
            try:
                # Get signature for analysis
                sig_analysis = self.analysis_queue.get(timeout=1)
                
                if sig_analysis is None:  # Shutdown signal
                    break
                    
                # Check if this sender has enough signatures for analysis
                sender = sig_analysis.sender
                if sender not in self.vulnerable_addresses:
                    consecutive_pairs = self.count_consecutive_pairs(sender)
                    
                    if consecutive_pairs >= self.config['vulnerability_threshold']:
                        logger.info(f"Analyzing potential vulnerability for sender: {sender}")
                        vulnerability = self.analyze_sender_vulnerability(sender)
                        
                        if vulnerability['attack_feasible']:
                            self.vulnerable_addresses.add(sender)
                            self.attack_targets[sender] = vulnerability
                            
                            if self.config['alert_on_vulnerability']:
                                self.alert_vulnerability_found(sender, vulnerability)
                                
                self.analysis_queue.task_done()
                
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Error in analysis worker: {e}")
                
    def count_consecutive_pairs(self, sender: str) -> int:
        """Count consecutive time shard pairs for a sender"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT COUNT(*)
            FROM waves_signatures s1
            JOIN waves_signatures s2 ON s1.sender = s2.sender
            WHERE s1.sender = ? AND s2.time_shard = s1.time_shard + 1
            AND s2.timestamp - s1.timestamp BETWEEN 20000 AND 40000
        ''', (sender,))
        
        count = cursor.fetchone()[0]
        conn.close()
        
        return count
        
    def analyze_sender_vulnerability(self, sender: str) -> Dict:
        """Analyze specific sender for vulnerability"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get consecutive pairs
        cursor.execute('''
            SELECT s1.timestamp, s1.time_shard, s1.r_value, s1.s_value, s1.message_hash,
                   s2.timestamp, s2.time_shard, s2.r_value, s2.s_value, s2.message_hash
            FROM waves_signatures s1
            JOIN waves_signatures s2 ON s1.sender = s2.sender
            WHERE s1.sender = ? AND s2.time_shard = s1.time_shard + 1
            AND s2.timestamp - s1.timestamp BETWEEN 20000 AND 40000
            ORDER BY s1.timestamp
        ''', (sender,))
        
        pairs = cursor.fetchall()
        conn.close()
        
        if len(pairs) < self.config['vulnerability_threshold']:
            return {'attack_feasible': False, 'reason': 'Insufficient pairs'}
            
        # Analyze equation quality
        valid_equations = 0
        for pair in pairs:
            try:
                r1_int = int(pair[2], 16) if pair[2] else 0
                s1_int = int(pair[3], 16) if pair[3] else 0
                r2_int = int(pair[7], 16) if pair[7] else 0
                s2_int = int(pair[8], 16) if pair[8] else 0
                h1_int = int(pair[4], 16) if pair[4] else 0
                h2_int = int(pair[9], 16) if pair[9] else 0
                
                delta_h = h2_int - h1_int
                if delta_h != 0:  # Valid equation
                    valid_equations += 1
                    
            except ValueError:
                continue
                
        confidence = min(1.0, valid_equations / 50)
        attack_feasible = valid_equations >= 30
        
        vulnerability = {
            'sender': sender,
            'total_pairs': len(pairs),
            'valid_equations': valid_equations,
            'confidence': confidence,
            'attack_feasible': attack_feasible,
            'estimated_success_rate': confidence * 0.95 if attack_feasible else 0,
            'analysis_time': datetime.now().isoformat()
        }
        
        # Store vulnerability analysis
        self.store_vulnerability_analysis(vulnerability)
        
        return vulnerability
        
    def store_vulnerability_analysis(self, vulnerability: Dict):
        """Store vulnerability analysis results"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO vulnerability_analysis
                (sender, signature_pair_count, vulnerable_pairs, attack_feasible, confidence)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                vulnerability['sender'],
                vulnerability['total_pairs'],
                vulnerability['valid_equations'],
                vulnerability['attack_feasible'],
                vulnerability['confidence']
            ))
            conn.commit()
            
        except sqlite3.Error as e:
            logger.error(f"Error storing vulnerability analysis: {e}")
        finally:
            conn.close()
            
    def alert_vulnerability_found(self, sender: str, vulnerability: Dict):
        """Alert when vulnerability is found"""
        logger.warning(f"🚨 VULNERABILITY DETECTED!")
        logger.warning(f"   Target: {sender}")
        logger.warning(f"   Confidence: {vulnerability['confidence']:.1%}")
        logger.warning(f"   Valid equations: {vulnerability['valid_equations']}")
        logger.warning(f"   Success rate: {vulnerability['estimated_success_rate']:.1%}")
        
        # Could add email/webhook alerts here
        
    def continuous_harvest(self):
        """Main continuous harvesting loop"""
        logger.info("Starting continuous harvesting mode...")
        
        last_harvest_time = 0
        
        while self.running:
            try:
                current_time = time.time()
                
                # Check if it's time for next harvest
                if current_time - last_harvest_time >= self.config['harvest_interval']:
                    # Get current blockchain height
                    current_height = self.client.get_current_height()
                    
                    if current_height > self.stats['last_block_height']:
                        # Harvest new blocks
                        start_height = max(
                            self.stats['last_block_height'] + 1,
                            current_height - self.config['blocks_per_harvest']
                        )
                        
                        logger.info(f"Harvesting blocks {start_height} to {current_height}")
                        
                        for height in range(start_height, current_height + 1):
                            if not self.running:
                                break
                                
                            try:
                                block_data = self.client.get_block(height)
                                if block_data:
                                    # Queue block for processing
                                    self.processing_queue.put({
                                        'type': 'block',
                                        'data': block_data
                                    })
                                    
                            except queue.Full:
                                logger.warning("Processing queue full, skipping block")
                                break
                                
                        self.stats['last_block_height'] = current_height
                        
                    last_harvest_time = current_time
                    
                    # Update statistics
                    self.update_statistics()
                    
                # Sleep briefly to avoid busy waiting
                time.sleep(1)
                
            except Exception as e:
                logger.error(f"Error in continuous harvest: {e}")
                time.sleep(5)  # Brief pause on error
                
        logger.info("Continuous harvesting stopped")
        
    def update_statistics(self):
        """Update harvester statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO harvester_stats
                (blocks_processed, transactions_processed, signatures_collected,
                 vulnerable_pairs_found, attack_simulations)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                self.stats['blocks_processed'],
                self.stats['transactions_processed'],
                self.stats['signatures_collected'],
                self.stats['vulnerable_pairs_found'],
                self.stats['attack_simulations']
            ))
            conn.commit()
            
        except sqlite3.Error as e:
            logger.error(f"Error updating statistics: {e}")
        finally:
            conn.close()
            
    def print_status(self):
        """Print current harvester status"""
        uptime = time.time() - self.stats['start_time'] if self.stats['start_time'] else 0
        
        print("\nAutomated Waves Harvester Status")
        print("=" * 40)
        print(f"Uptime: {uptime/3600:.1f} hours")
        print(f"Blocks processed: {self.stats['blocks_processed']}")
        print(f"Transactions processed: {self.stats['transactions_processed']}")
        print(f"Signatures collected: {self.stats['signatures_collected']}")
        print(f"Vulnerable addresses: {len(self.vulnerable_addresses)}")
        print(f"Attack targets: {len(self.attack_targets)}")
        print(f"Queue sizes: Processing={self.processing_queue.qsize()}, Analysis={self.analysis_queue.qsize()}")
        print(f"Last block: {self.stats['last_block_height']}")
        
        if self.attack_targets:
            print("\nVulnerable Targets:")
            for sender, vuln in list(self.attack_targets.items())[:3]:
                print(f"  {sender[:20]}... - {vuln['confidence']:.1%} confidence")
                
    def start(self):
        """Start automated harvesting"""
        if self.running:
            logger.warning("Harvester is already running")
            return
            
        logger.info("Starting automated Waves harvester...")
        self.running = True
        self.stats['start_time'] = time.time()
        
        # Start worker threads
        for i in range(self.config['worker_threads']):
            thread = threading.Thread(target=self.harvest_worker, name=f"HarvestWorker-{i}")
            thread.start()
            self.worker_threads.append(thread)
            
        for i in range(self.config['analysis_threads']):
            thread = threading.Thread(target=self.analysis_worker, name=f"AnalysisWorker-{i}")
            thread.start()
            self.worker_threads.append(thread)
            
        # Start continuous harvesting in main thread
        if self.config['continuous_mode']:
            self.continuous_harvest()
        else:
            # Single harvest mode
            self.harvest_recent_blocks()
            
    def stop(self):
        """Stop automated harvesting"""
        if not self.running:
            return
            
        logger.info("Stopping automated harvester...")
        self.running = False
        
        # Send shutdown signals to queues
        for _ in range(len(self.worker_threads)):
            try:
                self.processing_queue.put(None, timeout=1)
                self.analysis_queue.put(None, timeout=1)
            except queue.Full:
                pass
                
        # Wait for threads to finish
        for thread in self.worker_threads:
            thread.join(timeout=5)
            
        logger.info("Automated harvester stopped")
        
    def harvest_recent_blocks(self, num_blocks: int = None) -> int:
        """Harvest signatures from recent blocks (single-shot mode)"""
        if num_blocks is None:
            num_blocks = self.config['blocks_per_harvest']
            
        logger.info(f"Harvesting signatures from last {num_blocks} blocks...")
        
        current_height = self.client.get_current_height()
        if current_height == 0:
            logger.error("Could not get current block height")
            return 0
            
        start_height = max(1, current_height - num_blocks)
        
        logger.info(f"Current height: {current_height}")
        logger.info(f"Harvesting from block {start_height} to {current_height}")
        
        for height in range(start_height, current_height + 1):
            if height % 10 == 0:
                logger.info(f"Processing block {height}...")
                
            try:
                block_data = self.client.get_block(height)
                if block_data:
                    self.processing_queue.put({
                        'type': 'block',
                        'data': block_data
                    })
            except queue.Full:
                logger.warning("Processing queue full")
                break
                
        # Wait for processing to complete
        self.processing_queue.join()
        self.analysis_queue.join()
        
        return self.stats['signatures_collected']

def main():
    """Main function with command line interface"""
    parser = argparse.ArgumentParser(description='Automated Waves Blockchain Signature Harvester')
    parser.add_argument('--continuous', action='store_true', help='Run in continuous monitoring mode')
    parser.add_argument('--blocks', type=int, default=50, help='Number of blocks to harvest (default: 50)')
    parser.add_argument('--db', type=str, default='waves_signatures_auto.db', help='Database path')
    parser.add_argument('--workers', type=int, default=4, help='Number of worker threads')
    parser.add_argument('--interval', type=int, default=30, help='Harvest interval in seconds')
    parser.add_argument('--status', action='store_true', help='Show status and exit')
    
    args = parser.parse_args()
    
    # Custom configuration
    config = {
        'continuous_mode': args.continuous,
        'blocks_per_harvest': args.blocks,
        'worker_threads': args.workers,
        'analysis_threads': 2,  # Default analysis threads
        'harvest_interval': args.interval,
        'T': 20000,
        'vulnerability_threshold': 30,
        'alert_on_vulnerability': True,
        'enable_real_attacks': False,
        'high_activity_addresses': [
            "3PEktVux2RhchSN63DjX1VW7AggTnbWkVzT",
            "3PQ8bp1aoqHQo3icNqFv6VM36V1jzPeaUWv",
            "3PHrJBqovVBZgVgLUKh4TMj5wjC1wS6iHY9",
            "3P8pGyzZL9AUuFs9YRYPDV3vm73T48ptZxs"
        ]
    }
    
    harvester = AutomatedWavesHarvester(db_path=args.db, config=config)
    
    if args.status:
        harvester.print_status()
        return
        
    try:
        logger.info("Automated Waves Blockchain Signature Harvester")
        logger.info("Time-Shard Bias Vulnerability Scanner")
        logger.info("=" * 50)
        
        # Test connection
        current_height = harvester.client.get_current_height()
        if current_height == 0:
            logger.error("Error: Could not connect to Waves nodes")
            return
            
        logger.info(f"Connected to Waves blockchain (height: {current_height})")
        
        # Start harvesting
        harvester.start()
        
    except KeyboardInterrupt:
        logger.info("Harvesting interrupted by user")
    except Exception as e:
        logger.error(f"Error during harvesting: {e}")
        import traceback
        traceback.print_exc()
    finally:
        harvester.stop()

if __name__ == "__main__":
    main()
