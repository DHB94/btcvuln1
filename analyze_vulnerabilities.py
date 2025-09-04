#!/usr/bin/env python3
"""
Comprehensive Vulnerability Pattern Analyzer
Analyze the actual vulnerability patterns in our collected signatures
"""

import sqlite3
import hashlib
from collections import defaultdict, Counter
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class VulnerabilityAnalyzer:
    def __init__(self):
        self.db_path = 'data/production_crypto.db'
        self.n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
        
    def analyze_database(self):
        """Comprehensive analysis of signature patterns"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        logger.info("=" * 60)
        logger.info("COMPREHENSIVE VULNERABILITY PATTERN ANALYSIS")
        logger.info("=" * 60)
        
        # Basic statistics
        c.execute('SELECT COUNT(*) FROM signatures')
        total_sigs = c.fetchone()[0]
        
        c.execute('SELECT COUNT(DISTINCT sender) FROM signatures')
        unique_senders = c.fetchone()[0]
        
        c.execute('SELECT COUNT(DISTINCT r_hex) FROM signatures')
        unique_r_values = c.fetchone()[0]
        
        logger.info(f"Total signatures: {total_sigs:,}")
        logger.info(f"Unique senders: {unique_senders:,}")
        logger.info(f"Unique R values: {unique_r_values:,}")
        logger.info(f"R value reuse rate: {(total_sigs - unique_r_values) / total_sigs * 100:.2f}%")
        
        # Check for direct nonce reuse
        logger.info("\n--- DIRECT NONCE REUSE ANALYSIS ---")
        c.execute('''
            SELECT r_hex, COUNT(*) as count, GROUP_CONCAT(sender) as senders
            FROM signatures 
            GROUP BY r_hex 
            HAVING count > 1 
            ORDER BY count DESC 
            LIMIT 10
        ''')
        
        nonce_reuse_cases = c.fetchall()
        if nonce_reuse_cases:
            logger.warning(f"Found {len(nonce_reuse_cases)} cases of nonce reuse!")
            for r_hex, count, senders in nonce_reuse_cases:
                sender_list = list(set(senders.split(',')))
                logger.warning(f"  R={r_hex[:16]}... used {count} times by {len(sender_list)} sender(s)")
                if len(sender_list) == 1:
                    logger.warning(f"    🎯 SAME SENDER NONCE REUSE: {sender_list[0]}")
        else:
            logger.info("No direct nonce reuse found")
            
        # Analyze time-shard patterns
        logger.info("\n--- TIME-SHARD PATTERN ANALYSIS ---")
        c.execute('''
            SELECT time_shard, COUNT(*) as count, COUNT(DISTINCT sender) as unique_senders
            FROM signatures 
            GROUP BY time_shard 
            HAVING count > 1 
            ORDER BY count DESC 
            LIMIT 20
        ''')
        
        time_shard_clusters = c.fetchall()
        logger.info(f"Time shards with multiple signatures: {len(time_shard_clusters)}")
        
        vulnerable_shards = []
        for shard, count, unique_senders in time_shard_clusters:
            if count >= 3:  # Potential for attack
                logger.info(f"  Shard {shard}: {count} signatures from {unique_senders} senders")
                vulnerable_shards.append((shard, count, unique_senders))
                
        # Analyze specific senders with clustering
        logger.info("\n--- SENDER CLUSTERING ANALYSIS ---")
        c.execute('''
            SELECT sender, COUNT(*) as total_sigs, 
                   COUNT(DISTINCT time_shard) as unique_shards,
                   MIN(time_shard) as min_shard, MAX(time_shard) as max_shard
            FROM signatures 
            GROUP BY sender 
            HAVING total_sigs >= 3 
            ORDER BY total_sigs DESC 
            LIMIT 10
        ''')
        
        clustered_senders = c.fetchall()
        for sender, total_sigs, unique_shards, min_shard, max_shard in clustered_senders:
            clustering_ratio = unique_shards / total_sigs
            logger.info(f"  {sender}: {total_sigs} sigs, {unique_shards} shards, ratio={clustering_ratio:.3f}")
            
            if clustering_ratio < 0.5:  # High clustering
                logger.warning(f"    🎯 HIGH TIME CLUSTERING: {sender}")
                self.analyze_sender_detailed(c, sender)
                
        # Check for k-value patterns (mathematical analysis)
        logger.info("\n--- MATHEMATICAL PATTERN ANALYSIS ---")
        self.analyze_k_patterns(c)
        
        conn.close()
        
    def analyze_sender_detailed(self, c, sender):
        """Detailed analysis of a specific sender's signatures"""
        c.execute('''
            SELECT r_hex, s_hex, message_hash, time_shard, timestamp, tx_hash
            FROM signatures 
            WHERE sender = ? 
            ORDER BY timestamp ASC
        ''', (sender,))
        
        signatures = c.fetchall()
        logger.info(f"      Detailed analysis of {len(signatures)} signatures:")
        
        # Check for patterns in nonce generation
        r_values = [int(sig[0], 16) for sig in signatures]
        s_values = [int(sig[1], 16) for sig in signatures]
        
        # Check for arithmetic progressions in k values
        k_estimates = []
        for i in range(len(signatures)):
            r = r_values[i]
            s = s_values[i]
            h = int(signatures[i][2], 16)
            
            # Estimate k assuming we don't know the private key
            # This is not the actual k, but can reveal patterns
            try:
                k_estimate = (h * pow(s, self.n-2, self.n)) % self.n
                k_estimates.append(k_estimate)
            except:
                continue
                
        # Look for small differences between consecutive k estimates
        if len(k_estimates) >= 2:
            diffs = []
            for i in range(1, len(k_estimates)):
                diff = (k_estimates[i] - k_estimates[i-1]) % self.n
                if diff > self.n // 2:
                    diff = diff - self.n  # Convert to smallest absolute value
                diffs.append(abs(diff))
                
            if diffs:
                avg_diff = sum(diffs) / len(diffs)
                min_diff = min(diffs)
                max_diff = max(diffs)
                
                logger.info(f"      K-estimate differences: avg={avg_diff:.0f}, min={min_diff}, max={max_diff}")
                
                if max_diff < 2**20:  # Small differences suggest vulnerability
                    logger.warning(f"      🎯 SMALL K DIFFERENCES DETECTED - POTENTIAL VULNERABILITY!")
                    return True
                    
        return False
        
    def analyze_k_patterns(self, c):
        """Analyze potential patterns in k values across signatures"""
        # Get signatures from the same time shards
        c.execute('''
            SELECT time_shard, GROUP_CONCAT(r_hex) as r_values, 
                   GROUP_CONCAT(s_hex) as s_values,
                   GROUP_CONCAT(message_hash) as h_values,
                   COUNT(*) as count
            FROM signatures 
            GROUP BY time_shard 
            HAVING count >= 2 
            ORDER BY count DESC 
            LIMIT 5
        ''')
        
        for row in c.fetchall():
            shard, r_str, s_str, h_str, count = row
            
            r_values = [int(r, 16) for r in r_str.split(',')]
            s_values = [int(s, 16) for s in s_str.split(',')]
            h_values = [int(h, 16) for h in h_str.split(',')]
            
            logger.info(f"  Analyzing {count} signatures from shard {shard}")
            
            # Check if they could be from the same k (nonce reuse)
            if len(set(r_values)) == 1:  # Same r = same k
                logger.warning(f"    🔥 NONCE REUSE DETECTED in shard {shard}!")
                continue
                
            # Check for predictable k differences
            self.check_predictable_k_differences(r_values, s_values, h_values, shard)
            
    def check_predictable_k_differences(self, r_values, s_values, h_values, shard):
        """Check for predictable differences in k values"""
        if len(r_values) < 2:
            return
            
        # For each pair, check if k2 - k1 could be small
        for i in range(len(r_values)):
            for j in range(i+1, len(r_values)):
                r1, s1, h1 = r_values[i], s_values[i], h_values[i]
                r2, s2, h2 = r_values[j], s_values[j], h_values[j]
                
                # Try to find small k difference
                self.test_small_k_difference(r1, s1, h1, r2, s2, h2, shard)
                
    def test_small_k_difference(self, r1, s1, h1, r2, s2, h2, shard):
        """Test if two signatures have a small k difference"""
        # If k2 = k1 + ε, then we have:
        # s1 * (k1 + ε) = h1 + r1 * d
        # s2 * k1 = h2 + r2 * d - s2 * ε
        
        # Test small epsilon values
        for epsilon in range(-1000, 1001):
            if epsilon == 0:
                continue
                
            try:
                # From the equations, solve for d and k1
                # This is a simplified test - in practice needs more careful algebra
                
                # If the math works out with small epsilon, we found vulnerability
                numerator = (h2 * s1 - h1 * s2 + s1 * s2 * epsilon) % self.n
                denominator = (r2 * s1 - r1 * s2) % self.n
                
                if denominator != 0:
                    # This is a simplified check
                    if numerator % denominator == 0:
                        # Potential vulnerability found
                        logger.warning(f"    🎯 POTENTIAL VULNERABILITY: shard {shard}, ε={epsilon}")
                        return True
                        
            except:
                continue
                
        return False
        
    def generate_attack_recommendations(self):
        """Generate specific attack recommendations based on analysis"""
        logger.info("\n" + "=" * 60)
        logger.info("ATTACK RECOMMENDATIONS")
        logger.info("=" * 60)
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Find the most promising targets
        c.execute('''
            SELECT sender, COUNT(*) as sig_count, 
                   COUNT(DISTINCT time_shard) as shard_count,
                   MIN(vulnerability_score) as min_score,
                   MAX(vulnerability_score) as max_score,
                   AVG(vulnerability_score) as avg_score
            FROM signatures 
            WHERE vulnerability_score > 0
            GROUP BY sender 
            HAVING sig_count >= 3 
            ORDER BY avg_score DESC, sig_count DESC 
            LIMIT 5
        ''')
        
        targets = c.fetchall()
        
        for sender, sig_count, shard_count, min_score, max_score, avg_score in targets:
            logger.info(f"\n🎯 TARGET: {sender}")
            logger.info(f"   Signatures: {sig_count}, Shards: {shard_count}, Avg Score: {avg_score:.1f}")
            
            # Specific recommendations
            if shard_count == 1:
                logger.info("   💡 RECOMMENDATION: Test for nonce reuse or deterministic k")
            elif shard_count < sig_count * 0.5:
                logger.info("   💡 RECOMMENDATION: Time-shard bias attack with clustering")
            else:
                logger.info("   💡 RECOMMENDATION: Traditional lattice attack")
                
        conn.close()

def main():
    analyzer = VulnerabilityAnalyzer()
    analyzer.analyze_database()
    analyzer.generate_attack_recommendations()

if __name__ == '__main__':
    main()
