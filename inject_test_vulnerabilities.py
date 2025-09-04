#!/usr/bin/env python3
"""
Test script to inject vulnerable signatures for testing attack execution
"""

import sqlite3
import json
import time
from datetime import datetime

def create_vulnerable_signatures():
    """Create signatures with known nonce reuse for testing"""
    
    # Known test case with nonce reuse (same k used twice)
    # Private key: 0x1234567890abcdef (for testing only)
    test_signatures = [
        {
            'blockchain': 'ethereum',
            'tx_hash': '0xtest001',
            'r': '0x8b7ce36c9e0a0b8c8bc7f8b1e8f9e7b1c7d6e5f4a3b2c1d0e9f8a7b6c5d4e3f2',
            's': '0x7a6b5c4d3e2f1e9d8c7b6a5f4e3d2c1b0a9f8e7d6c5b4a3f2e1d0c9b8a7f6e5',
            'message_hash': '0x1111111111111111111111111111111111111111111111111111111111111111',
            'timestamp': int(time.time() * 1000)
        },
        {
            'blockchain': 'ethereum', 
            'tx_hash': '0xtest002',
            'r': '0x8b7ce36c9e0a0b8c8bc7f8b1e8f9e7b1c7d6e5f4a3b2c1d0e9f8a7b6c5d4e3f2',  # Same r (same nonce)
            's': '0x9c8b7a6f5e4d3c2b1a0f9e8d7c6b5a4f3e2d1c0b9a8f7e6d5c4b3a2f1e0d9c8',  # Different s
            'message_hash': '0x2222222222222222222222222222222222222222222222222222222222222222',  # Different message
            'timestamp': int(time.time() * 1000)
        }
    ]
    
    return test_signatures

def inject_test_signatures():
    """Inject vulnerable test signatures into the database"""
    
    conn = sqlite3.connect('data/autonomous_hunter.db')
    cursor = conn.cursor()
    
    # Get the latest session ID
    cursor.execute("SELECT MAX(id) FROM hunting_sessions")
    session_result = cursor.fetchone()
    session_id = session_result[0] if session_result[0] else 1
    
    signatures = create_vulnerable_signatures()
    
    for sig in signatures:
        cursor.execute("""
            INSERT INTO signature_harvests 
            (session_id, blockchain, block_number, tx_hash, signature_r, signature_s, signature_v, message_hash, timestamp, analyzed)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session_id,
            sig['blockchain'],
            999999,  # Mock block number
            sig['tx_hash'],
            sig['r'],
            sig['s'],
            '0x1c',  # Mock v value
            sig['message_hash'],
            datetime.now().isoformat(),
            False
        ))
    
    conn.commit()
    conn.close()
    
    print(f"✅ Injected {len(signatures)} vulnerable test signatures")
    print("🎯 These signatures use the same nonce (r value) and should trigger nonce reuse attack")

if __name__ == "__main__":
    inject_test_signatures()
