#!/usr/bin/env python3
"""
Fixed Attack Implementations
Corrected mathematical implementations of cryptanalytic attacks
"""

import secrets
import hashlib
from fpylll import IntegerMatrix, LLL, BKZ
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class FixedAttacks:
    def __init__(self):
        self.n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141  # secp256k1 order
        
    def fixed_differential_bias_attack(self, r1, s1, h1, r2, s2, h2, max_epsilon=1000):
        """
        Corrected differential bias attack implementation
        
        ECDSA equations:
        s1 * k1 ≡ h1 + r1 * d (mod n)
        s2 * k2 ≡ h2 + r2 * d (mod n)
        
        If k2 = k1 + ε, then:
        s2 * (k1 + ε) ≡ h2 + r2 * d (mod n)
        s2 * k1 + s2 * ε ≡ h2 + r2 * d (mod n)
        """
        try:
            logger.info("🔬 Executing corrected differential bias attack...")
            
            for epsilon in range(-max_epsilon, max_epsilon + 1):
                if epsilon == 0:
                    continue
                    
                try:
                    # From the equations:
                    # s1 * k1 = h1 + r1 * d  ... (1)
                    # s2 * k1 + s2 * ε = h2 + r2 * d  ... (2)
                    
                    # Solve for k1 and d
                    # From (1): k1 = (h1 + r1 * d) * s1^(-1)
                    # Substitute into (2): s2 * (h1 + r1 * d) * s1^(-1) + s2 * ε = h2 + r2 * d
                    
                    # Rearrange: s2 * (h1 + r1 * d) * s1^(-1) - r2 * d = h2 - s2 * ε
                    # s2 * h1 * s1^(-1) + s2 * r1 * d * s1^(-1) - r2 * d = h2 - s2 * ε
                    # d * (s2 * r1 * s1^(-1) - r2) = h2 - s2 * ε - s2 * h1 * s1^(-1)
                    
                    s1_inv = pow(s1, self.n - 2, self.n)
                    
                    # Coefficient of d
                    d_coeff = (s2 * r1 * s1_inv - r2) % self.n
                    
                    # Right hand side
                    rhs = (h2 - s2 * epsilon - s2 * h1 * s1_inv) % self.n
                    
                    if d_coeff != 0:
                        d = (rhs * pow(d_coeff, self.n - 2, self.n)) % self.n
                        
                        # Verify the solution
                        k1 = ((h1 + r1 * d) * s1_inv) % self.n
                        k2 = (k1 + epsilon) % self.n
                        
                        # Check both original equations
                        check1 = (s1 * k1 - h1 - r1 * d) % self.n
                        check2 = (s2 * k2 - h2 - r2 * d) % self.n
                        
                        if check1 == 0 and check2 == 0:
                            logger.warning(f"🔑 SUCCESS! Found ε={epsilon}, d={hex(d)[:16]}...")
                            return hex(d), epsilon
                            
                except Exception:
                    continue
                    
            logger.info("🔬 Differential bias attack: no solution found")
            return None, None
            
        except Exception as e:
            logger.error(f"Differential bias attack failed: {e}")
            return None, None
            
    def fixed_lattice_attack(self, signatures):
        """
        Corrected lattice attack for HNP (Hidden Number Problem)
        
        For ECDSA, we have: s * k ≡ h + r * d (mod n)
        Rearranged: d ≡ (s * k - h) * r^(-1) (mod n)
        
        If k has bias (e.g., MSB known), this becomes an HNP instance.
        """
        try:
            logger.info("🔬 Executing corrected lattice attack...")
            
            if len(signatures) < 3:
                logger.warning("Need at least 3 signatures for lattice attack")
                return None
                
            # Build lattice matrix for HNP
            m = len(signatures)
            
            # We're looking for short vector that reveals the private key
            lattice = IntegerMatrix(m + 1, m + 1)
            
            # Build the matrix
            for i, (r, s, h, k_actual) in enumerate(signatures):
                # Convert to HNP form: α_i * x + β_i ≡ λ_i (mod n)
                # where x is the private key, α_i and β_i are known, λ_i is unknown but small
                
                r_inv = pow(r, self.n - 2, self.n) if r != 0 else 0
                alpha_i = (s * r_inv) % self.n  # coefficient of k
                beta_i = (-h * r_inv) % self.n  # constant term
                
                # Matrix construction for CVP/HNP
                lattice[i, i] = self.n  # Diagonal entries
                lattice[i, m] = alpha_i  # Coefficients
                lattice[m, i] = beta_i   # Constants
                
            lattice[m, m] = 1  # Scaling factor
            
            # Apply LLL reduction
            LLL.reduction(lattice)
            
            # Check for short vectors that might reveal the private key
            for i in range(min(5, lattice.nrows)):
                vector = [lattice[i, j] for j in range(lattice.ncols)]
                
                # Look for vectors with small entries except possibly the last one
                if all(abs(v) < 2**16 for v in vector[:-1]):
                    candidate = abs(vector[-1]) % self.n
                    if candidate != 0 and candidate < self.n:
                        logger.info(f"🎯 Lattice found candidate: {hex(candidate)[:16]}...")
                        return hex(candidate)
                        
            logger.info("🔬 Lattice attack: no solution found")
            return None
            
        except Exception as e:
            logger.error(f"Lattice attack failed: {e}")
            return None
            
    def test_corrected_implementations(self):
        """Test the corrected attack implementations"""
        logger.info("🧪 TESTING CORRECTED ATTACK IMPLEMENTATIONS")
        logger.info("=" * 60)
        
        # Generate test private key
        private_key = secrets.randbelow(self.n)
        logger.info(f"Test private key: {hex(private_key)}")
        
        # Test 1: Corrected differential bias attack
        logger.info("\n--- Testing Corrected Differential Bias Attack ---")
        success_diff = self.test_corrected_differential_bias(private_key)
        
        # Test 2: Corrected lattice attack
        logger.info("\n--- Testing Corrected Lattice Attack ---")
        success_lattice = self.test_corrected_lattice_attack(private_key)
        
        # Summary
        logger.info("\n" + "=" * 60)
        logger.info("CORRECTED IMPLEMENTATION TEST RESULTS")
        logger.info("=" * 60)
        logger.info(f"Differential bias attack: {'✅ PASS' if success_diff else '❌ FAIL'}")
        logger.info(f"Lattice attack: {'✅ PASS' if success_lattice else '❌ FAIL'}")
        
        if success_diff and success_lattice:
            logger.warning("🎉 ALL CORRECTED ATTACKS WORKING!")
            return True
        else:
            logger.error("❌ Some attacks still need fixing")
            return False
            
    def test_corrected_differential_bias(self, private_key):
        """Test corrected differential bias attack"""
        try:
            # Create signatures with known small k difference
            k1 = secrets.randbelow(self.n)
            epsilon = 123  # Known small difference
            k2 = (k1 + epsilon) % self.n
            
            h1 = secrets.randbelow(self.n)
            h2 = secrets.randbelow(self.n)
            
            # Generate r values (simplified - in reality comes from elliptic curve)
            r1 = secrets.randbelow(self.n)
            r2 = secrets.randbelow(self.n)
            
            # Calculate s values using ECDSA formula: s = k^(-1) * (h + r * d)
            k1_inv = pow(k1, self.n - 2, self.n)
            k2_inv = pow(k2, self.n - 2, self.n)
            
            s1 = (k1_inv * (h1 + r1 * private_key)) % self.n
            s2 = (k2_inv * (h2 + r2 * private_key)) % self.n
            
            logger.info(f"Created test signatures with ε={epsilon}")
            logger.info(f"  Expected private key: {hex(private_key)[:16]}...")
            
            # Execute corrected attack
            recovered_key, recovered_epsilon = self.fixed_differential_bias_attack(
                r1, s1, h1, r2, s2, h2, max_epsilon=200
            )
            
            if recovered_key and int(recovered_key, 16) == private_key:
                logger.warning(f"🔑 DIFFERENTIAL BIAS SUCCESS! Recovered ε={recovered_epsilon}")
                return True
            else:
                logger.error("❌ Differential bias attack failed")
                return False
                
        except Exception as e:
            logger.error(f"Differential bias test failed: {e}")
            return False
            
    def test_corrected_lattice_attack(self, private_key):
        """Test corrected lattice attack"""
        try:
            # Create multiple signatures for lattice attack
            signatures = []
            
            for i in range(4):
                k = secrets.randbelow(self.n)
                h = secrets.randbelow(self.n)
                r = secrets.randbelow(self.n)
                
                # Calculate s using ECDSA: s = k^(-1) * (h + r * d)
                k_inv = pow(k, self.n - 2, self.n)
                s = (k_inv * (h + r * private_key)) % self.n
                
                signatures.append((r, s, h, k))
                
            logger.info(f"Created {len(signatures)} test signatures for lattice attack")
            
            # Execute corrected lattice attack
            recovered_key = self.fixed_lattice_attack(signatures)
            
            if recovered_key and int(recovered_key, 16) == private_key:
                logger.warning("🔑 LATTICE ATTACK SUCCESS!")
                return True
            else:
                logger.error("❌ Lattice attack failed")
                return False
                
        except Exception as e:
            logger.error(f"Lattice attack test failed: {e}")
            return False

def main():
    attacks = FixedAttacks()
    attacks.test_corrected_implementations()

if __name__ == '__main__':
    main()
