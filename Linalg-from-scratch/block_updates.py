import numpy as np
import time
from solvers import lu_factorization, lu_solve

def schur_complement_solve(A, B, C, D, f, g):
    """
    Solves the block 2x2 system:
    [ A  B ] [ x1 ] = [ f ]
    [ C  D ] [ x2 ]   [ g ]
    using the Schur complement S = D - C A^{-1} B.
    All operations implemented from scratch.
    """
    n1 = A.shape[0]
    n2 = D.shape[0]
    
    # Factorize A
    P_A, L_A, U_A = lu_factorization(A)
    
    # Compute A^{-1} f
    Ainv_f = lu_solve(P_A, L_A, U_A, f)
    
    # Compute A^{-1} B column by column
    Ainv_B = np.zeros_like(B, dtype=float)
    for col in range(B.shape[1]):
        Ainv_B[:, col] = lu_solve(P_A, L_A, U_A, B[:, col])
        
    # Form Schur complement S = D - C @ (A^{-1} B)
    C_Ainv_B = C @ Ainv_B
    S = D - C_Ainv_B
    
    # RHS for x2: rhs2 = g - C @ (A^{-1} f)
    rhs2 = g - C @ Ainv_f
    
    # Solve S x2 = rhs2
    P_S, L_S, U_S = lu_factorization(S)
    x2 = lu_solve(P_S, L_S, U_S, rhs2)
    
    # Solve A x1 = f - B x2
    rhs1 = f - B @ x2
    x1 = lu_solve(P_A, L_A, U_A, rhs1)
    
    return np.concatenate([x1, x2])

def schur_block_inverse(A, B, C, D):
    """
    Computes block inverse of:
    [ A  B ]
    [ C  D ]
    via Schur complement S = D - C A^{-1} B.
    """
    n1 = A.shape[0]
    n2 = D.shape[0]
    
    P_A, L_A, U_A = lu_factorization(A)
    A_inv = np.zeros_like(A, dtype=float)
    I_n1 = np.eye(n1, dtype=float)
    for j in range(n1):
        A_inv[:, j] = lu_solve(P_A, L_A, U_A, I_n1[:, j])
        
    Ainv_B = A_inv @ B
    S = D - C @ Ainv_B
    
    P_S, L_S, U_S = lu_factorization(S)
    S_inv = np.zeros_like(S, dtype=float)
    I_n2 = np.eye(n2, dtype=float)
    for j in range(n2):
        S_inv[:, j] = lu_solve(P_S, L_S, U_S, I_n2[:, j])
        
    top_right = -Ainv_B @ S_inv
    bottom_left = -S_inv @ C @ A_inv
    top_left = A_inv - top_right @ (C @ A_inv)
    bottom_right = S_inv
    
    M_inv = np.block([
        [top_left, top_right],
        [bottom_left, bottom_right]
    ])
    return M_inv

def sherman_morrison_update(A_inv, u, v):
    """
    Computes (A + u v^T)^{-1} given A^{-1} via the Sherman-Morrison formula:
    (A + u v^T)^{-1} = A^{-1} - (A^{-1} u v^T A^{-1}) / (1 + v^T A^{-1} u)
    """
    u = np.array(u, dtype=float)
    v = np.array(v, dtype=float)
    
    w = A_inv @ u
    z = v @ A_inv
    
    denom = 1.0 + np.dot(v, w)
    if abs(denom) < 1e-15:
        raise ValueError("Denominator in Sherman-Morrison update is near zero (singular update).")
        
    rank1_update = np.outer(w, z) / denom
    return A_inv - rank1_update

def incremental_log_det(log_det_prev, A_inv, u, v):
    """
    Computes log |det(A + u v^T)| incrementally from log |det(A)| using the
    matrix determinant lemma:
    det(A + u v^T) = (1 + v^T A^{-1} u) det(A)
    log |det(A + u v^T)| = log |det(A)| + log |1 + v^T A^{-1} u|
    """
    factor = 1.0 + np.dot(v, A_inv @ u)
    if abs(factor) < 1e-15:
        raise ValueError("Matrix determinant after update is zero (singular).")
    return log_det_prev + np.log(abs(factor))

def woodbury_solve(diag_A, U, C, V, b):
    """
    Solves (diag(diag_A) + U C V) x = b using Woodbury matrix identity:
    (A + U C V)^{-1} = A^{-1} - A^{-1} U (C^{-1} + V A^{-1} U)^{-1} V A^{-1}
    where A is diagonal (so A^{-1} is O(n)).
    U is n x k, C is k x k, V is k x n, with k << n.
    """
    n = len(diag_A)
    k = C.shape[0]
    
    inv_diag = 1.0 / diag_A
    Ainv_b = inv_diag * b
    
    Ainv_U = np.zeros_like(U, dtype=float)
    for i in range(n):
        Ainv_U[i, :] = inv_diag[i] * U[i, :]
        
    P_C, L_C, U_C = lu_factorization(C)
    C_inv = np.zeros_like(C, dtype=float)
    I_k = np.eye(k, dtype=float)
    for j in range(k):
        C_inv[:, j] = lu_solve(P_C, L_C, U_C, I_k[:, j])
        
    M = C_inv + V @ Ainv_U
    
    rhs_M = V @ Ainv_b
    P_M, L_M, U_M = lu_factorization(M)
    y = lu_solve(P_M, L_M, U_M, rhs_M)
    
    x = Ainv_b - Ainv_U @ y
    return x

def cost_accounting_benchmark(n=200, k=5):
    """
    Compares the cost (theoretical FLOPs and runtime) of:
    1. Direct dense LU solve of (D + U C V) x = b
    2. Woodbury low-rank solve of (D + U C V) x = b
    """
    np.random.seed(42)
    diag_A = np.random.uniform(1.0, 5.0, size=n)
    U = np.random.standard_normal((n, k))
    C = np.eye(k)
    V = np.random.standard_normal((k, n))
    b = np.random.standard_normal(n)
    
    M_dense = np.diag(diag_A) + U @ C @ V
    
    t0 = time.perf_counter()
    P, L, U_mat = lu_factorization(M_dense)
    x_dense = lu_solve(P, L, U_mat, b)
    t_dense = time.perf_counter() - t0
    
    t0 = time.perf_counter()
    x_woodbury = woodbury_solve(diag_A, U, C, V, b)
    t_woodbury = time.perf_counter() - t0
    
    diff = np.sqrt(np.sum((x_dense - x_woodbury) ** 2))
    
    flops_dense = (2.0 / 3.0) * (n ** 3) + 2.0 * (n ** 2)
    flops_woodbury = n + 2 * n * k + 2 * k * n * k + (2.0 / 3.0) * (k ** 3) + 2 * (k ** 2) + 2 * k * n + 2 * n * k
    
    return {
        "n": n,
        "k": k,
        "t_dense": t_dense,
        "t_woodbury": t_woodbury,
        "speedup": t_dense / (t_woodbury + 1e-12),
        "flops_dense": flops_dense,
        "flops_woodbury": flops_woodbury,
        "flops_ratio": flops_dense / flops_woodbury,
        "solution_diff": diff
    }

    top_right = -Ainv_B @ S_inv
    bottom_left = -S_inv @ C @ A_inv
    top_left = A_inv - top_right @ (C @ A_inv)
    bottom_right = S_inv
    
    M_inv = np.block([
        [top_left, top_right],
        [bottom_left, bottom_right]
    ])
    return M_inv
