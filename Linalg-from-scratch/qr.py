import numpy as np

def householder_qr(A):
    """
    Computes QR factorization A = Q R using Householder reflections.
    Stable and production-quality.
    """
    A = np.array(A, dtype=float)
    m, n = A.shape
    Q = np.eye(m, dtype=float)
    R = A.copy()
    
    for k in range(min(m - 1, n)):
        x = R[k:, k]
        norm_x = 0.0
        for val in x:
            norm_x += val * val
        norm_x = np.sqrt(norm_x)
        
        if norm_x < 1e-15:
            continue
            
        alpha = -np.sign(x[0]) * norm_x
        if abs(alpha) < 1e-15:
            alpha = -norm_x
            
        u = x.copy()
        u[0] -= alpha
        norm_u = 0.0
        for val in u:
            norm_u += val * val
        norm_u = np.sqrt(norm_u)
        
        if norm_u > 1e-15:
            for i in range(len(u)):
                u[i] /= norm_u
                
            # Apply transformation to R: R[k:, k:] = R[k:, k:] - 2 * u * (u^T R[k:, k:])
            sub_R = R[k:, k:]
            # u^T R[k:, k:]
            utR = np.zeros(sub_R.shape[1], dtype=float)
            for j in range(sub_R.shape[1]):
                s = 0.0
                for i in range(len(u)):
                    s += u[i] * sub_R[i, j]
                utR[j] = s
                
            # R[k:, k:] -= 2 * u * utR
            for i in range(len(u)):
                for j in range(sub_R.shape[1]):
                    sub_R[i, j] -= 2.0 * u[i] * utR[j]
                    
            # Apply transformation to Q: Q[:, k:] = Q[:, k:] - 2 * (Q[:, k:] u) u^T
            sub_Q = Q[:, k:]
            # Q[:, k:] u
            Qu = np.zeros(sub_Q.shape[0], dtype=float)
            for i in range(sub_Q.shape[0]):
                s = 0.0
                for j in range(len(u)):
                    s += sub_Q[i, j] * u[j]
                Qu[i] = s
                
            for i in range(sub_Q.shape[0]):
                for j in range(len(u)):
                    sub_Q[i, j] -= 2.0 * Qu[i] * u[j]
                    
    # Clean up upper triangular part of R
    for i in range(m):
        for j in range(n):
            if i > j:
                R[i, j] = 0.0
                
    return Q, R

def modified_gram_schmidt(A):
    """
    Computes QR factorization A = Q R using Modified Gram-Schmidt.
    Optional secondary QR method.
    """
    A = np.array(A, dtype=float)
    m, n = A.shape
    Q = np.zeros((m, n), dtype=float)
    R = np.zeros((n, n), dtype=float)
    
    V = A.copy()
    for j in range(n):
        # norm of column j
        s = 0.0
        for i in range(m):
            s += V[i, j] ** 2
        norm_j = np.sqrt(s)
        R[j, j] = norm_j
        if norm_j > 1e-15:
            for i in range(m):
                Q[i, j] = V[i, j] / norm_j
        for k in range(j + 1, n):
            # R[j, k] = Q[:, j]^T V[:, k]
            dot = 0.0
            for i in range(m):
                dot += Q[i, j] * V[i, k]
            R[j, k] = dot
            for i in range(m):
                V[i, k] -= Q[i, j] * dot
    return Q, R

def qr_least_squares(A, b):
    """
    Solves min ||A x - b||_2 using QR factorization.
    Q R x = b => R x = Q^T b. Uses back substitution.
    """
    from solvers import back_substitution
    A = np.array(A, dtype=float)
    b = np.array(b, dtype=float)
    m, n = A.shape
    
    Q, R = householder_qr(A)
    # Q^T b
    QTb = Q.T @ b
    # R1 x = QTb[:n] where R1 is top n x n of R
    R1 = R[:n, :n]
    b1 = QTb[:n]
    x = back_substitution(R1, b1)
    return x

def polynomial_fit(x, y, degree):
    """
    Fits a polynomial of given degree to data points (x, y) using QR-based least squares.
    Returns coefficients, residual norm, coefficient error (if analytic/known or residual),
    and conditioning diagnostics (condition number of Vandermonde matrix).
    """
    x = np.array(x, dtype=float)
    y = np.array(y, dtype=float)
    m = len(x)
    n = degree + 1
    
    # Build Vandermonde matrix V[i, j] = x[i]^j
    V = np.zeros((m, n), dtype=float)
    for i in range(m):
        val = 1.0
        for j in range(n):
            V[i, j] = val
            val *= x[i]
            
    # Condition number estimate from column norms / singular values or QR R diagonal
    Q, R = householder_qr(V)
    R1 = R[:n, :n]
    # Condition number of R1 (approximate condition number of V)
    diag_R = np.abs(np.diag(R1))
    max_diag = np.max(diag_R)
    min_diag = np.min(diag_R)
    cond_num = max_diag / (min_diag + 1e-15)
    
    coeffs = qr_least_squares(V, y)
    
    # Residual
    fit_y = V @ coeffs
    residual_vec = fit_y - y
    residual_norm = np.sqrt(np.sum(residual_vec ** 2))
    
    return {
        "coefficients": coeffs,
        "residual_norm": residual_norm,
        "condition_number": cond_num,
        "Vandermonde": V
    }
