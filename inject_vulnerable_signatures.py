#!/usr/bin/env python3
"""
Test injection of vulnerable signatures with timing bias
This will create signatures with known nonce relationships to test our attacks
"""

import sqlite3
import time
import hashlib
import random
from datetime import datetime

# Simulate timing-biased signatures
def create_timing_biased_signatures():
    """Create signatures with known timing bias for testing"""
    
    # Mock private key 
    private_key = 0x1234567890abcdef1234567890abcdef12345678
    
    # Base timestamp
    base_time = int(time.time() * 1000)
    
    # Create signatures with predictable nonce differences
    signatures = []
    
    for i in range(10):
        # Create timing-biased nonce (simulating timestamp-based generation)
        timestamp = base_time + (i * 20000)  # 20 second intervals
        nonce_seed = timestamp // 20000  # Time shard
        
        # Generate r, s, z values
        r = (nonce_seed * 123456789) % (2**256)
        s = (nonce_seed * 987654321 + private_key) % (2**256)
        z = random.randint(1, 2**256)
        
        sig = {
            'session_id': 1,
            'blockchain': 'ethereum',
            'block_number': 18000000 + i,
            'tx_hash': f'0x{hashlib.sha256(f"test_tx_{i}".encode()).hexdigest()}',
            'signature_r': hex(r),
            'signature_s': hex(s),
            'signature_v': '0x1b',
            'message_hash': hex(z),
            'timestamp': datetime.now().isoformat(),
            'analyzed': False
        }
        signatures.append(sig)
    
    return signatures

def inject_vulnerable_signatures():
    """Inject vulnerable signatures into the database"""
    
    # Mock private key 
    private_key = 0x1234567890abcdef1234567890abcdef12345678
    
    db_path = 'data/autonomous_hunter.db'
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create vulnerable signatures
        vulnerable_sigs = create_timing_biased_signatures()
        
        print(f"🎯 Injecting {len(vulnerable_sigs)} vulnerable signatures...")
        
        for sig in vulnerable_sigs:
            cursor.execute("""
                INSERT INTO signature_harvests 
                (session_id, blockchain, block_number, tx_hash, signature_r, signature_s, signature_v, message_hash, timestamp, analyzed)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                sig['session_id'],
                sig['blockchain'], 
                sig['block_number'],
                sig['tx_hash'],
                sig['signature_r'],
                sig['signature_s'],
                sig['signature_v'],
                sig['message_hash'],
                sig['timestamp'],
                sig['analyzed']
            ))
        
        conn.commit()
        print(f"✅ Successfully injected {len(vulnerable_sigs)} vulnerable signatures")
        
        # Also create signatures with exact nonce reuse
        print("🎯 Creating signatures with exact nonce reuse...")
        
        # Use same nonce for two different messages
        nonce = 0x123456789abcdef123456789abcdef12
        r_common = (nonce * 123) % (2**256)
        
        for i in range(2):
            z = random.randint(1, 2**256)
            s = (nonce + z * private_key) % (2**256)
            
            cursor.execute("""
                INSERT INTO signature_harvests 
                (session_id, blockchain, block_number, tx_hash, signature_r, signature_s, signature_v, message_hash, timestamp, analyzed)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                1,
                'ethereum',
                18000100 + i,
                f'0x{hashlib.sha256(f"nonce_reuse_{i}".encode()).hexdigest()}',
                hex(r_common),  # Same r value!
                hex(s),
                '0x1b',
                hex(z),
                datetime.now().isoformat(),
                False
            ))
        
        conn.commit()
        print("✅ Successfully injected nonce reuse signatures")
        
        # Check total signatures
        cursor.execute("SELECT COUNT(*) FROM signature_harvests")
        total = cursor.fetchone()[0]
        print(f"📊 Total signatures in database: {total}")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Error injecting signatures: {e}")

if __name__ == "__main__":
    inject_vulnerable_signatures()
