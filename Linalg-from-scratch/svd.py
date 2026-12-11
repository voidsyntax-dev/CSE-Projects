import numpy as np

def jacobi_svd(A, max_sweeps=100, tol=1e-12):
    """
    Computes SVD of matrix A using the one-sided Jacobi (Hestenes) algorithm.
    Returns U, S, Vt such that A = U @ diag(S) @ Vt.
    Does not form A^T A, ensuring high numerical stability.
    """
    A_orig = np.array(A, dtype=float)
    m, n = A_orig.shape
    
    transposed = False
    if m < n:
        # Transpose so that rows >= cols
        W = A_orig.T.copy()
        m_curr, n_curr = W.shape
        transposed = True
    else:
        W = A_orig.copy()
        m_curr, n_curr = m, n
        
    V = np.eye(n_curr, dtype=float)
    
    for sweep in range(max_sweeps):
        converged = True
        for p in range(n_curr - 1):
            for q in range(p + 1, n_curr):
                # Compute inner products of columns p and q
                alpha = 0.0
                beta = 0.0
                gamma = 0.0
                for i in range(m_curr):
                    wp = W[i, p]
                    wq = W[i, q]
                    alpha += wp * wp
                    beta += wq * wq
                    gamma += wp * wq
                    
                denom = np.sqrt(alpha * beta)
                if denom > 1e-15 and abs(gamma) / denom > tol:
                    converged = False
                    
                    # Compute Jacobi rotation angle
                    # tan(2 theta) = 2 * gamma / (beta - alpha)
                    zeta = (beta - alpha) / (2.0 * gamma)
                    sign_zeta = 1.0 if zeta >= 0.0 else -1.0
                    t = sign_zeta / (abs(zeta) + np.sqrt(1.0 + zeta * zeta))
                    c = 1.0 / np.sqrt(1.0 + t * t)
                    s = t * c
                    
                    # Update columns p and q of W
                    for i in range(m_curr):
                        wp = W[i, p]
                        wq = W[i, q]
                        W[i, p] = c * wp - s * wq
                        W[i, q] = s * wp + c * wq
                        
                    # Update columns p and q of V
                    for i in range(n_curr):
                        vp = V[i, p]
                        vq = V[i, q]
                        V[i, p] = c * vp - s * vq
                        V[i, q] = s * vp + c * vq
                        
        if converged:
            break
            
    # Compute singular values (norms of columns of W)
    singular_values = np.zeros(n_curr, dtype=float)
    for j in range(n_curr):
        col_norm = 0.0
        for i in range(m_curr):
            col_norm += W[i, j] ** 2
        singular_values[j] = np.sqrt(col_norm)
        
    # Sort singular values in descending order
    idx = np.argsort(-singular_values)
    singular_values = singular_values[idx]
    W = W[:, idx]
    V = V[:, idx]
    
    # Compute U: U[:, j] = W[:, j] / S[j]
    U = np.zeros((m_curr, n_curr), dtype=float)
    for j in range(n_curr):
        if singular_values[j] > 1e-14:
            for i in range(m_curr):
                U[i, j] = W[i, j] / singular_values[j]
                
    Vt = V.T
    
    if transposed:
        # A_orig = (U_curr @ diag(S) @ Vt_curr)^T = V_curr @ diag(S) @ U_curr^T
        U_final = V
        Vt_final = U.T
        return U_final, singular_values, Vt_final
    else:
        return U, singular_values, Vt

def svd_reconstruction(U, S, Vt):
    """
    Reconstructs matrix A from U, S, Vt: A_rec = U @ diag(S) @ Vt.
    """
    m = U.shape[0]
    n = Vt.shape[1]
    k = len(S)
    
    A_rec = np.zeros((m, n), dtype=float)
    for r in range(k):
        s = S[r]
        if s > 0:
            for i in range(m):
                u_ir = U[i, r] * s
                for j in range(n):
                    A_rec[i, j] += u_ir * Vt[r, j]
    return A_rec

def numerical_rank(S, rtol=1e-12):
    """
    Computes numerical rank with thresholding based on max singular value.
    """
    if len(S) == 0:
        return 0
    max_s = S[0]
    threshold = rtol * max_s
    rank = 0
    for s in S:
        if s > threshold:
            rank += 1
    return rank

def matrix_condition_number(S):
    """
    Computes condition number sigma_max / sigma_min.
    """
    if len(S) == 0:
        return 1.0
    max_s = S[0]
    min_s = S[-1]
    if min_s < 1e-15:
        return float('inf')
    return max_s / min_s

def pseudo_inverse(A, rtol=1e-12):
    """
    Computes Moore-Penrose pseudo-inverse A^+ = V @ Sigma^+ @ U^T using Jacobi SVD.
    """
    U, S, Vt = jacobi_svd(A)
    m, n = A.shape
    V = Vt.T
    
    max_s = S[0] if len(S) > 0 else 0.0
    threshold = rtol * max_s
    
    A_pinv = np.zeros((n, m), dtype=float)
    for r in range(len(S)):
        s = S[r]
        if s > threshold:
            inv_s = 1.0 / s
            for i in range(n):
                vi = V[i, r] * inv_s
                for j in range(m):
                    A_pinv[i, j] += vi * U[j, r]
    return A_pinv

def null_space(Vt, rank):
    """
    Returns null space basis from the right singular vectors (rows of Vt from index 'rank' onward).
    Null space vectors are columns of V (or rows of Vt transposed).
    """
    V = Vt.T
    return V[:, rank:]

def svd_least_squares(A, b, rtol=1e-12):
    """
    Solves least squares min ||A x - b||_2 using SVD pseudo-inverse: x = A^+ b.
    """
    A_pinv = pseudo_inverse(A, rtol=rtol)
    return A_pinv @ b
