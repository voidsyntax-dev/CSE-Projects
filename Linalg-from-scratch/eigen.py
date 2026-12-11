import numpy as np
from qr import householder_qr

def power_method(A, max_iter=1000, tol=1e-12):
    """
    Computes the dominant eigenvalue and eigenvector of A using the Power Method
    with Rayleigh quotient and convergence diagnostics.
    """
    A = np.array(A, dtype=float)
    n = A.shape[0]
    if A.shape[1] != n:
        raise ValueError("Matrix A must be square.")
        
    np.random.seed(42)
    v = np.random.standard_normal(n)
    v_norm = np.sqrt(np.sum(v * v))
    v = v / v_norm
    
    eigenvalue = 0.0
    history = []
    converged = False
    
    for it in range(max_iter):
        w = A @ v
        # Rayleigh quotient: (v^T A v) / (v^T v)
        v_dot_w = np.sum(v * w)
        v_dot_v = np.sum(v * v)
        new_eigenvalue = v_dot_w / v_dot_v
        
        # Residual: ||A v - lambda v||
        res_vec = w - new_eigenvalue * v
        res_norm = np.sqrt(np.sum(res_vec * res_vec))
        
        # Convergence measure
        diff = abs(new_eigenvalue - eigenvalue)
        history.append({
            "iteration": it + 1,
            "eigenvalue": new_eigenvalue,
            "residual": res_norm,
            "delta_lambda": diff
        })
        
        w_norm = np.sqrt(np.sum(w * w))
        if w_norm < 1e-15:
            break
        v_next = w / w_norm
        
        # Ensure consistent sign
        if np.dot(v_next, v) < 0:
            v_next = -v_next
            
        if diff < tol and res_norm < 1e-8:
            converged = True
            v = v_next
            eigenvalue = new_eigenvalue
            break
            
        v = v_next
        eigenvalue = new_eigenvalue
        
    return {
        "eigenvalue": eigenvalue,
        "eigenvector": v,
        "converged": converged,
        "iterations": len(history),
        "residual": history[-1]["residual"] if history else None,
        "history": history
    }

def deflate_symmetric(A, v, lambda_val):
    """
    Performs Hotelling deflation for symmetric matrix A:
    A' = A - lambda * v * v^T
    Assumes ||v||_2 = 1.
    """
    A = np.array(A, dtype=float)
    v = np.array(v, dtype=float)
    v_norm = np.sqrt(np.sum(v * v))
    v = v / v_norm
    n = len(v)
    
    A_deflated = A.copy()
    for i in range(n):
        for j in range(n):
            A_deflated[i, j] -= lambda_val * v[i] * v[j]
            
    return A_deflated

def orthogonal_iteration(A, k, max_iter=1000, tol=1e-10):
    """
    Computes k dominant eigenpairs using orthogonal iteration (subspace iteration).
    Uses Householder QR to maintain orthogonality at every step.
    """
    A = np.array(A, dtype=float)
    n = A.shape[0]
    if A.shape[1] != n:
        raise ValueError("Matrix A must be square.")
    if k > n:
        raise ValueError("k cannot exceed matrix dimension.")
        
    np.random.seed(123)
    X = np.random.standard_normal((n, k))
    Q, _ = householder_qr(X)
    Q = Q[:, :k]
    
    residuals = []
    converged = False
    
    for it in range(max_iter):
        Z = A @ Q
        Q_next, R = householder_qr(Z)
        Q_next = Q_next[:, :k]
        
        # Subspace change metric: ||Q_next Q_next^T - Q Q^T||_F
        # Or column-wise alignment
        max_angle_diff = 0.0
        for col in range(k):
            dot = abs(np.sum(Q_next[:, col] * Q[:, col]))
            max_angle_diff = max(max_angle_diff, 1.0 - dot)
            
        Q = Q_next
        if max_angle_diff < tol:
            converged = True
            break
            
    # Compute Rayleigh quotient matrix: M = Q^T A Q (k x k)
    M = Q.T @ A @ Q
    # For symmetric matrices, M is diagonalized.
    # For general matrices, diagonals of M provide Rayleigh quotient eigenvalues
    eigenvalues = np.zeros(k, dtype=float)
    eigenvectors = np.zeros((n, k), dtype=float)
    res_norms = np.zeros(k, dtype=float)
    
    for i in range(k):
        qi = Q[:, i]
        lam = np.sum(qi * (A @ qi)) / np.sum(qi * qi)
        eigenvalues[i] = lam
        eigenvectors[:, i] = qi
        r = A @ qi - lam * qi
        res_norms[i] = np.sqrt(np.sum(r * r))
        
    return {
        "eigenvalues": eigenvalues,
        "eigenvectors": eigenvectors,
        "residuals": res_norms,
        "iterations": it + 1,
        "converged": converged
    }
