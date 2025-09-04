#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Blockchain Signature Harvester
Large-scale signature collection and vulnerability detection
Implements the "Harvest-at-Scale" methodology (S5)

@author: cryptanalyst
"""

import json
import requests
import time
import sqlite3
import hashlib
import concurrent.futures
from typing import List, Dict, Set, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from collections import defaultdict
import secp256k1_simple as ice

@dataclass
class BlockchainSignature:
    """Comprehensive signature data structure"""
    txid: str
    input_index: int
    r: str
    s: str
    z: str
    pubkey: str
    address: str
    timestamp: Optional[int] = None
    block_height: Optional[int] = None
    fee: Optional[int] = None
    script_type: Optional[str] = None

class SignatureDatabase:
    """SQLite database for signature storage and analysis"""
    
    def __init__(self, db_path: str = "signatures.db"):
        self.db_path = db_path
        self.init_database()
        
    def init_database(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS signatures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                txid TEXT NOT NULL,
                input_index INTEGER NOT NULL,
                r TEXT NOT NULL,
                s TEXT NOT NULL,
                z TEXT NOT NULL,
                pubkey TEXT NOT NULL,
                address TEXT NOT NULL,
                timestamp INTEGER,
                block_height INTEGER,
                fee INTEGER,
                script_type TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Indexes for fast lookups
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_r ON signatures(r)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_address ON signatures(address)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON signatures(timestamp)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_pubkey ON signatures(pubkey)')
        
        conn.commit()
        conn.close()
        
    def store_signature(self, sig: BlockchainSignature):
        """Store signature in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO signatures 
            (txid, input_index, r, s, z, pubkey, address, timestamp, block_height, fee, script_type)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            sig.txid, sig.input_index, sig.r, sig.s, sig.z, sig.pubkey,
            sig.address, sig.timestamp, sig.block_height, sig.fee, sig.script_type
        ))
        
        conn.commit()
        conn.close()
        
    def find_r_reuse(self) -> List[Tuple[str, List[Dict]]]:
        """Find signatures with identical R values"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT r, COUNT(*) as count
            FROM signatures 
            GROUP BY r 
            HAVING count > 1
            ORDER BY count DESC
        ''')
        
        reused_r = []
        for r_value, count in cursor.fetchall():
            cursor.execute('SELECT * FROM signatures WHERE r = ?', (r_value,))
            signatures = [dict(zip([col[0] for col in cursor.description], row)) 
                         for row in cursor.fetchall()]
            reused_r.append((r_value, signatures))
            
        conn.close()
        return reused_r
        
    def find_temporal_patterns(self, time_window: int = 60) -> List[List[Dict]]:
        """Find signatures within specified time window"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM signatures 
            WHERE timestamp IS NOT NULL 
            ORDER BY address, timestamp
        ''')
        
        signatures = [dict(zip([col[0] for col in cursor.description], row)) 
                     for row in cursor.fetchall()]
        
        # Group by address and find temporal clusters
        address_groups = defaultdict(list)
        for sig in signatures:
            address_groups[sig['address']].append(sig)
            
        temporal_clusters = []
        for address, sigs in address_groups.items():
            if len(sigs) < 2:
                continue
                
            # Find signatures within time window
            for i in range(len(sigs)):
                cluster = [sigs[i]]
                for j in range(i+1, len(sigs)):
                    if sigs[j]['timestamp'] - sigs[i]['timestamp'] <= time_window * 1000:
                        cluster.append(sigs[j])
                    else:
                        break
                        
                if len(cluster) >= 2:
                    temporal_clusters.append(cluster)
                    
        conn.close()
        return temporal_clusters

class BlockchainHarvester:
    """
    Large-scale blockchain signature harvesting
    Implements automated scraping and vulnerability detection
    """
    
    def __init__(self, db_path: str = "signatures.db"):
        self.db = SignatureDatabase(db_path)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'CryptoAnalysis-Research/1.0'
        })
        
    def extract_signature_from_script(self, script_hex: str) -> Optional[Tuple[str, str, str]]:
        """
        Extract R, S, pubkey from scriptSig
        Simplified version - real implementation needs full DER parsing
        """
        try:
            if len(script_hex) < 20:
                return None
                
            # Parse DER signature (simplified)
            script_bytes = bytes.fromhex(script_hex)
            
            # Look for signature pattern
            if len(script_bytes) < 70:
                return None
                
            # Extract signature length
            sig_len = script_bytes[0]
            if sig_len < 6 or sig_len > 73:
                return None
                
            sig_data = script_bytes[1:1+sig_len]
            
            # Parse DER structure
            if sig_data[0] != 0x30 or len(sig_data) < 8:
                return None
                
            # Extract R value
            r_len = sig_data[3]
            if r_len > 33 or r_len < 1:
                return None
                
            r_bytes = sig_data[4:4+r_len]
            r = r_bytes.hex()
            
            # Extract S value  
            s_offset = 4 + r_len + 2
            if s_offset >= len(sig_data):
                return None
                
            s_len = sig_data[s_offset-1]
            if s_len > 33 or s_len < 1:
                return None
                
            s_bytes = sig_data[s_offset:s_offset+s_len]
            s = s_bytes.hex()
            
            # Extract pubkey (after signature)
            pubkey_offset = 1 + sig_len + 1
            if pubkey_offset >= len(script_bytes):
                return None
                
            pubkey_len = script_bytes[pubkey_offset]
            if pubkey_len not in [33, 65]:  # Compressed or uncompressed
                return None
                
            pubkey = script_bytes[pubkey_offset+1:pubkey_offset+1+pubkey_len].hex()
            
            return r, s, pubkey
            
        except Exception:
            return None
            
    def fetch_bitcoin_transactions(self, block_height: int) -> List[Dict]:
        """
        Fetch Bitcoin transactions from a specific block
        Uses blockstream.info API
        """
        try:
            # Get block hash
            url = f"https://blockstream.info/api/block-height/{block_height}"
            response = self.session.get(url, timeout=10)
            block_hash = response.text.strip()
            
            # Get block transactions
            url = f"https://blockstream.info/api/block/{block_hash}/txs"
            response = self.session.get(url, timeout=30)
            
            if response.status_code == 200:
                return response.json()
            else:
                return []
                
        except Exception as e:
            print(f"Error fetching block {block_height}: {e}")
            return []
            
    def process_bitcoin_transaction(self, tx_data: Dict, block_height: int) -> List[BlockchainSignature]:
        """Process Bitcoin transaction and extract signatures"""
        signatures = []
        
        txid = tx_data['txid']
        timestamp = tx_data.get('status', {}).get('block_time')
        
        # Process each input
        for input_index, tx_input in enumerate(tx_data.get('vin', [])):
            scriptsig = tx_input.get('scriptsig', '')
            
            if not scriptsig:
                continue
                
            # Extract signature components
            sig_data = self.extract_signature_from_script(scriptsig)
            if not sig_data:
                continue
                
            r, s, pubkey = sig_data
            
            # Calculate message hash (Z value) - simplified
            # Real implementation needs full transaction serialization
            tx_copy = tx_data.copy()
            tx_copy['vin'][input_index]['scriptsig'] = ''  # Clear for signing
            
            # Simplified Z calculation
            tx_bytes = json.dumps(tx_copy, sort_keys=True).encode()
            z = hashlib.sha256(hashlib.sha256(tx_bytes).digest()).digest().hex()
            
            # Derive address from pubkey
            try:
                if len(pubkey) == 66:  # Compressed
                    address = ice.pubkey_to_address(0, False, pubkey)
                else:  # Uncompressed
                    address = ice.pubkey_to_address(0, True, pubkey)
            except:
                address = "unknown"
                
            sig = BlockchainSignature(
                txid=txid,
                input_index=input_index,
                r=r, s=s, z=z,
                pubkey=pubkey,
                address=address,
                timestamp=timestamp,
                block_height=block_height,
                script_type="P2PKH"  # Simplified
            )
            
            signatures.append(sig)
            
        return signatures
        
    def harvest_block_range(self, start_block: int, end_block: int, max_workers: int = 5):
        """
        Harvest signatures from a range of blocks
        Uses multithreading for parallel processing
        """
        print(f"Harvesting signatures from blocks {start_block} to {end_block}")
        
        total_signatures = 0
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit block processing tasks
            future_to_block = {
                executor.submit(self.fetch_bitcoin_transactions, block): block
                for block in range(start_block, end_block + 1)
            }
            
            for future in concurrent.futures.as_completed(future_to_block):
                block_height = future_to_block[future]
                
                try:
                    transactions = future.result()
                    block_signatures = 0
                    
                    # Process each transaction
                    for tx_data in transactions:
                        signatures = self.process_bitcoin_transaction(tx_data, block_height)
                        
                        # Store signatures in database
                        for sig in signatures:
                            self.db.store_signature(sig)
                            block_signatures += 1
                            
                    total_signatures += block_signatures
                    print(f"Block {block_height}: {block_signatures} signatures")
                    
                except Exception as e:
                    print(f"Error processing block {block_height}: {e}")
                    
        print(f"Total signatures harvested: {total_signatures}")
        
    def detect_vulnerabilities(self) -> Dict[str, Any]:
        """
        Automated vulnerability detection on harvested signatures
        """
        print("Scanning for vulnerabilities...")
        
        vulnerabilities = {
            "nonce_reuse": [],
            "temporal_patterns": [],
            "potential_bias": [],
            "statistics": {}
        }
        
        # 1. Detect nonce reuse (identical R values)
        print("Checking for nonce reuse...")
        r_reuse = self.db.find_r_reuse()
        
        for r_value, signatures in r_reuse:
            if len(signatures) >= 2:
                vulnerabilities["nonce_reuse"].append({
                    "r_value": r_value,
                    "signature_count": len(signatures),
                    "addresses": list(set(sig['address'] for sig in signatures)),
                    "signatures": signatures[:5]  # Limit output
                })
                
        print(f"Found {len(r_reuse)} R-value collisions")
        
        # 2. Detect temporal patterns
        print("Analyzing temporal patterns...")
        temporal_clusters = self.db.find_temporal_patterns(time_window=60)
        
        for cluster in temporal_clusters:
            if len(cluster) >= 3:  # Significant pattern
                vulnerabilities["temporal_patterns"].append({
                    "address": cluster[0]['address'],
                    "signature_count": len(cluster),
                    "time_span": cluster[-1]['timestamp'] - cluster[0]['timestamp'],
                    "signatures": cluster[:3]
                })
                
        print(f"Found {len(temporal_clusters)} temporal signature clusters")
        
        # 3. Basic statistics
        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM signatures')
        total_sigs = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(DISTINCT address) FROM signatures')
        unique_addresses = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(DISTINCT r) FROM signatures')
        unique_r_values = cursor.fetchone()[0]
        
        conn.close()
        
        vulnerabilities["statistics"] = {
            "total_signatures": total_sigs,
            "unique_addresses": unique_addresses,
            "unique_r_values": unique_r_values,
            "r_reuse_rate": (total_sigs - unique_r_values) / total_sigs if total_sigs > 0 else 0
        }
        
        return vulnerabilities

def demonstrate_harvesting():
    """Demonstrate the signature harvesting system"""
    print("=== Blockchain Signature Harvesting Demo ===")
    
    harvester = BlockchainHarvester("demo_signatures.db")
    
    # Simulate signature collection (real version would fetch from blockchain)
    print("\nSimulating signature collection...")
    
    # Generate some test signatures with vulnerabilities
    for i in range(50):
        # Create signature with potential reuse
        r_val = f"{'0' * 62}{i:02x}" if i < 3 else f"{'1' * 64}"  # Some reused R values
        
        sig = BlockchainSignature(
            txid=f"{'a' * 60}{i:04x}",
            input_index=0,
            r=r_val,
            s=f"{'b' * 64}",
            z=f"{'c' * 64}",
            pubkey=f"{'d' * 66}",
            address=f"1Address{i}",
            timestamp=int(time.time()) + i * 30,  # 30-second intervals
            block_height=700000 + i
        )
        
        harvester.db.store_signature(sig)
        
    # Detect vulnerabilities
    vulnerabilities = harvester.detect_vulnerabilities()
    
    print("\n=== Vulnerability Detection Results ===")
    print(f"Total signatures analyzed: {vulnerabilities['statistics']['total_signatures']}")
    print(f"Unique addresses: {vulnerabilities['statistics']['unique_addresses']}")
    print(f"R-value reuse instances: {len(vulnerabilities['nonce_reuse'])}")
    print(f"Temporal pattern clusters: {len(vulnerabilities['temporal_patterns'])}")
    
    # Show specific vulnerabilities
    if vulnerabilities['nonce_reuse']:
        print("\nNonce Reuse Detected:")
        for vuln in vulnerabilities['nonce_reuse'][:3]:
            print(f"  R-value: {vuln['r_value'][:16]}...")
            print(f"  Affected signatures: {vuln['signature_count']}")
            print(f"  Addresses: {vuln['addresses'][:3]}")
            
    print("\n=== Attack Feasibility Analysis ===")
    
    # Calculate attack success probability
    total_sigs = vulnerabilities['statistics']['total_signatures']
    reuse_count = len(vulnerabilities['nonce_reuse'])
    
    if reuse_count > 0:
        print(f"✓ Nonce reuse attack: {reuse_count} vulnerable signature pairs")
        print("  → Private key recovery: IMMEDIATE")
        
    temporal_count = len(vulnerabilities['temporal_patterns'])
    if temporal_count > 0:
        print(f"✓ Temporal correlation attack: {temporal_count} pattern clusters")
        print("  → Requires lattice analysis: 1-60 minutes")
        
    if total_sigs > 100:
        print(f"✓ Statistical bias detection: {total_sigs} signatures available")
        print("  → HNP attack feasible with sufficient bias")

if __name__ == "__main__":
    demonstrate_harvesting()
