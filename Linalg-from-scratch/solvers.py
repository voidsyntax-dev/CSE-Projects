import numpy as np

def forward_substitution(L, b):
    """
    Solves L y = b for lower triangular matrix L.
    Only uses basic array operations, loops, and scalar arithmetic.
    """
    n = len(b)
    y = np.zeros_like(b, dtype=float)
    for i in range(n):
        s = 0.0
        for j in range(i):
            s += L[i, j] * y[j]
        diag = L[i, i]
        if abs(diag) < 1e-15:
            raise ValueError(f"Zero or near-zero pivot encountered in forward substitution at index {i}")
        y[i] = (b[i] - s) / diag
    return y

def back_substitution(U, y):
    """
    Solves U x = y for upper triangular matrix U.
    Only uses basic array operations, loops, and scalar arithmetic.
    """
    n = len(y)
    x = np.zeros_like(y, dtype=float)
    for i in range(n - 1, -1, -1):
        s = 0.0
        for j in range(i + 1, n):
            s += U[i, j] * x[j]
        diag = U[i, i]
        if abs(diag) < 1e-15:
            raise ValueError(f"Zero or near-zero pivot encountered in back substitution at index {i}")
        x[i] = (y[i] - s) / diag
    return x

def lu_factorization(A):
    """
    Computes LU factorization with partial pivoting: P A = L U.
    Only uses basic array operations, loops, and scalar arithmetic.
    """
    A = np.array(A, dtype=float)
    n = A.shape[0]
    if A.shape[1] != n:
        raise ValueError("Matrix A must be square.")
    
    P = np.eye(n, dtype=float)
    L = np.eye(n, dtype=float)
    U = A.copy()
    
    for k in range(n):
        # Partial pivoting: find max in column k from row k to n-1
        max_idx = k
        max_val = abs(U[k, k])
        for i in range(k + 1, n):
            if abs(U[i, k]) > max_val:
                max_val = abs(U[i, k])
                max_idx = i
                
        if max_val < 1e-15:
            raise ValueError(f"Matrix is singular or nearly singular at column {k}.")
            
        if max_idx != k:
            # Swap rows in U
            for j in range(n):
                temp = U[k, j]
                U[k, j] = U[max_idx, j]
                U[max_idx, j] = temp
            # Swap rows in P
            for j in range(n):
                temp = P[k, j]
                P[k, j] = P[max_idx, j]
                P[max_idx, j] = temp
            # Swap rows in L (up to column k-1)
            for j in range(k):
                temp = L[k, j]
                L[k, j] = L[max_idx, j]
                L[max_idx, j] = temp
                
        # Elimination
        for i in range(k + 1, n):
            factor = U[i, k] / U[k, k]
            L[i, k] = factor
            for j in range(k, n):
                U[i, j] -= factor * U[k, j]
                
    return P, L, U

def lu_solve(P, L, U, b):
    """
    Solves A x = b given P, L, U from lu_factorization.
    P A = L U => L U x = P b.
    """
    Pb = P @ b
    y = forward_substitution(L, Pb)
    x = back_substitution(U, y)
    return x

def cholesky_spd(A):
    """
    Computes Cholesky factorization of SPD matrix A: A = L L^T.
    Includes positive-definiteness detection.
    """
    A = np.array(A, dtype=float)
    n = A.shape[0]
    if A.shape[1] != n:
        raise ValueError("Matrix A must be square.")
        
    L = np.zeros((n, n), dtype=float)
    for i in range(n):
        for j in range(i + 1):
            s = 0.0
            for k in range(j):
                s += L[i, k] * L[j, k]
                
            if i == j:
                val = A[i, i] - s
                if val <= 0.0:
                    raise ValueError(f"Matrix is not positive definite (pivot {val} at index {i}).")
                L[i, j] = np.sqrt(val)
            else:
                L[i, j] = (A[i, j] - s) / L[j, j]
    return L

def cholesky_log_det(L):
    """
    Computes log determinant of matrix A given its Cholesky factor L (A = L L^T).
    log det(A) = log det(L L^T) = 2 * sum(log(L[i, i])).
    """
    n = L.shape[0]
    s = 0.0
    for i in range(n):
        s += np.log(L[i, i])
    return 2.0 * s

def gaussian_sampling(mu, A, num_samples=1):
    """
    Samples from N(mu, A A^T) using Cholesky factor of A A^T or direct Cholesky of Sigma.
    If Sigma = A A^T is provided or generated.
    """
    mu = np.array(mu, dtype=float)
    d = len(mu)
    # Compute Sigma = A A^T
    Sigma = A @ A.T
    # Ensure symmetry
    Sigma = 0.5 * (Sigma + Sigma.T)
    # Add small jitter for numerical stability if needed
    try:
        L = cholesky_spd(Sigma)
    except ValueError:
        # Add jitter
        Sigma += 1e-10 * np.eye(d)
        L = cholesky_spd(Sigma)
        
    # Standard normal samples
    Z = np.random.standard_normal((d, num_samples))
    samples = np.zeros((d, num_samples), dtype=float)
    for col in range(num_samples):
        z = Z[:, col]
        # x = mu + L z
        x = mu.copy()
        for i in range(d):
            s = 0.0
            for j in range(i + 1):
                s += L[i, j] * z[j]
            x[i] += s
        samples[:, col] = x
    return samples if num_samples > 1 else samples[:, 0]
