import numpy as np
from solvers import (
    forward_substitution, back_substitution, lu_factorization, lu_solve,
    cholesky_spd, cholesky_log_det, gaussian_sampling
)
from qr import householder_qr, modified_gram_schmidt, qr_least_squares, polynomial_fit
from eigen import power_method, deflate_symmetric, orthogonal_iteration
from svd import (
    jacobi_svd, svd_reconstruction, numerical_rank, matrix_condition_number,
    pseudo_inverse, null_space, svd_least_squares
)
from block_updates import (
    schur_complement_solve, schur_block_inverse, sherman_morrison_update,
    incremental_log_det, woodbury_solve
)
from pca_faces import (
    center_data, pca_via_svd, compute_whitening, least_norm_underdetermined_solve,
    ridge_regression_dual, nearest_centroid_classifier
)

def test_solvers():
    print("[TEST] Running Linear Solvers Tests...")
    
    L = np.array([[2.0, 0.0], [1.5, 3.0]])
    b_fwd = np.array([4.0, 9.0])
    y = forward_substitution(L, b_fwd)
    assert np.allclose(L @ y, b_fwd, atol=1e-12), "Forward substitution failed."
    
    U = np.array([[3.0, 1.0], [0.0, 2.0]])
    b_back = np.array([7.0, 4.0])
    x = back_substitution(U, b_back)
    assert np.allclose(U @ x, b_back, atol=1e-12), "Back substitution failed."
    
    A = np.array([[2.0, 1.0, 1.0], [4.0, -6.0, 0.0], [-2.0, 7.0, 2.0]])
    b = np.array([5.0, -2.0, 9.0])
    P, L_lu, U_lu = lu_factorization(A)
    assert np.allclose(P @ A, L_lu @ U_lu, atol=1e-12), "LU factorization PA = LU failed."
    x_lu = lu_solve(P, L_lu, U_lu, b)
    assert np.allclose(A @ x_lu, b, atol=1e-12), "LU solve failed."
    
    A_spd = np.array([[4.0, 12.0, -16.0], [12.0, 37.0, -43.0], [-16.0, -43.0, 98.0]])
    L_chol = cholesky_spd(A_spd)
    assert np.allclose(L_chol @ L_chol.T, A_spd, atol=1e-12), "Cholesky A = L L^T failed."
    logdet = cholesky_log_det(L_chol)
    assert np.isclose(logdet, np.log(np.linalg.det(A_spd)), atol=1e-10), "Cholesky log det failed."
    
    A_non_spd = np.array([[1.0, 2.0], [2.0, 1.0]])
    try:
        cholesky_spd(A_non_spd)
        assert False, "Cholesky failed to raise ValueError for non-SPD matrix."
    except ValueError:
        pass
        
    np.random.seed(42)
    mu = np.array([1.0, -2.0])
    A_gen = np.array([[1.0, 0.5], [0.0, 1.0]])
    samples = gaussian_sampling(mu, A_gen, num_samples=1000)
    sample_mean = np.mean(samples, axis=1)
    assert np.allclose(sample_mean, mu, atol=0.2), "Gaussian sampling mean mismatch."
    
    print("  => Linear Solvers Tests PASSED!")

def test_qr():
    print("[TEST] Running QR & Least Squares Tests...")
    np.random.seed(42)
    A = np.random.standard_normal((6, 4))
    b = np.random.standard_normal(6)
    
    Q_h, R_h = householder_qr(A)
    assert np.allclose(A, Q_h @ R_h, atol=1e-12), "Householder QR decomposition failed."
    assert np.allclose(Q_h.T @ Q_h, np.eye(6), atol=1e-12), "Householder Q orthogonality failed."
    
    Q_mgs, R_mgs = modified_gram_schmidt(A)
    assert np.allclose(A, Q_mgs @ R_mgs, atol=1e-12), "MGS QR decomposition failed."
    assert np.allclose(Q_mgs.T @ Q_mgs, np.eye(4), atol=1e-12), "MGS Q orthogonality failed."
    
    x_ls = qr_least_squares(A, b)
    res_qr = np.linalg.norm(A @ x_ls - b)
    res_np = np.linalg.norm(A @ np.linalg.lstsq(A, b, rcond=None)[0] - b)
    assert np.isclose(res_qr, res_np, atol=1e-10), "QR Least Squares residual mismatch."
    
    x_pts = np.linspace(-1, 1, 10)
    y_true = 2.0 * x_pts**2 - 3.0 * x_pts + 5.0
    fit = polynomial_fit(x_pts, y_true, degree=2)
    assert fit["residual_norm"] < 1e-10, "Polynomial fit residual too high."
    assert np.allclose(fit["coefficients"], [5.0, -3.0, 2.0], atol=1e-10), "Polynomial coefficients incorrect."
    
    print("  => QR & Least Squares Tests PASSED!")

def test_eigen():
    print("[TEST] Running Eigenvalue Routines Tests...")
    V = np.array([[1, 1, 1], [1, 0, -2], [1, -1, 1]], dtype=float)
    V /= np.linalg.norm(V, axis=0)
    D = np.diag([10.0, 4.0, 1.0])
    A_sym = V @ D @ V.T
    
    pm_res = power_method(A_sym)
    assert np.isclose(pm_res["eigenvalue"], 10.0, atol=1e-8), "Power method eigenvalue incorrect."
    assert pm_res["residual"] < 1e-8, "Power method residual too high."
    
    v1 = pm_res["eigenvector"]
    lam1 = pm_res["eigenvalue"]
    A_def = deflate_symmetric(A_sym, v1, lam1)
    pm_res2 = power_method(A_def)
    assert np.isclose(pm_res2["eigenvalue"], 4.0, atol=1e-6), "Deflated power method failed to find 2nd eigenvalue."
    
    oi_res = orthogonal_iteration(A_sym, k=2)
    evals = sorted(oi_res["eigenvalues"], reverse=True)
    assert np.allclose(evals, [10.0, 4.0], atol=1e-6), "Orthogonal iteration eigenvalues mismatch."
    
    print("  => Eigenvalue Routines Tests PASSED!")

def test_svd():
    print("[TEST] Running Jacobi SVD Tests...")
    np.random.seed(42)
    
    A = np.random.standard_normal((7, 5))
    U, S, Vt = jacobi_svd(A)
    assert np.allclose(U.T @ U, np.eye(5), atol=1e-12), "U orthogonality failed."
    assert np.allclose(Vt @ Vt.T, np.eye(5), atol=1e-12), "V orthogonality failed."
    assert np.all(np.diff(S) <= 0), "Singular values not sorted descending."
    
    A_rec = svd_reconstruction(U, S, Vt)
    assert np.allclose(A, A_rec, atol=1e-12), "SVD reconstruction failed."
    
    A_pinv = pseudo_inverse(A)
    assert np.allclose(A @ A_pinv @ A, A, atol=1e-10), "Moore-Penrose condition 1 failed."
    assert np.allclose(A_pinv @ A @ A_pinv, A_pinv, atol=1e-10), "Moore-Penrose condition 2 failed."
    
    rank_known = 3
    U_rk = np.random.standard_normal((6, rank_known))
    V_rk = np.random.standard_normal((5, rank_known))
    A_lowrank = U_rk @ V_rk.T
    U_lr, S_lr, Vt_lr = jacobi_svd(A_lowrank)
    r_calc = numerical_rank(S_lr, rtol=1e-8)
    assert r_calc == rank_known, f"Numerical rank incorrect: expected {rank_known}, got {r_calc}."
    
    N_space = null_space(Vt_lr, r_calc)
    assert N_space.shape[1] == 5 - rank_known, "Null space dimension incorrect."
    assert np.linalg.norm(A_lowrank @ N_space) < 1e-10, "Null space vectors non-zero image."
    
    b = np.random.standard_normal(7)
    x_svd_ls = svd_least_squares(A, b)
    x_qr_ls = qr_least_squares(A, b)
    assert np.allclose(x_svd_ls, x_qr_ls, atol=1e-10), "SVD least squares mismatch with QR least squares."
    
    print("  => Jacobi SVD Tests PASSED!")

def test_block_updates():
    print("[TEST] Running Block & Update Routines Tests...")
    np.random.seed(42)
    
    A = np.array([[4.0, 1.0], [1.0, 3.0]])
    B = np.array([[1.0], [2.0]])
    C = np.array([[1.0, 2.0]])
    D = np.array([[5.0]])
    f = np.array([1.0, 2.0])
    g = np.array([3.0])
    
    M = np.block([[A, B], [C, D]])
    rhs = np.concatenate([f, g])
    
    x_schur = schur_complement_solve(A, B, C, D, f, g)
    assert np.allclose(M @ x_schur, rhs, atol=1e-12), "Schur complement solve failed."
    
    M_inv_schur = schur_block_inverse(A, B, C, D)
    assert np.allclose(M @ M_inv_schur, np.eye(3), atol=1e-12), "Schur block inverse failed."
    
    A_base = np.array([[3.0, 1.0], [1.0, 2.0]])
    P, L, U = lu_factorization(A_base)
    A_inv = np.zeros_like(A_base)
    for j in range(2):
        A_inv[:, j] = lu_solve(P, L, U, np.eye(2)[:, j])
        
    u = np.array([0.5, -1.0])
    v = np.array([1.5, 2.0])
    A_updated = A_base + np.outer(u, v)
    
    A_inv_sm = sherman_morrison_update(A_inv, u, v)
    assert np.allclose(A_updated @ A_inv_sm, np.eye(2), atol=1e-12), "Sherman-Morrison inverse update failed."
    
    log_det_base = np.log(np.linalg.det(A_base))
    log_det_inc = incremental_log_det(log_det_base, A_inv, u, v)
    log_det_exact = np.log(abs(np.linalg.det(A_updated)))
    assert np.isclose(log_det_inc, log_det_exact, atol=1e-10), "Incremental log det failed."
    
    diag_A = np.array([2.0, 4.0, 3.0, 5.0])
    U_w = np.random.standard_normal((4, 2))
    C_w = np.eye(2)
    V_w = np.random.standard_normal((2, 4))
    b_w = np.random.standard_normal(4)
    
    M_w = np.diag(diag_A) + U_w @ C_w @ V_w
    x_woodbury = woodbury_solve(diag_A, U_w, C_w, V_w, b_w)
    assert np.allclose(M_w @ x_woodbury, b_w, atol=1e-12), "Woodbury solve failed."
    
    print("  => Block & Update Routines Tests PASSED!")

def test_pca_and_classifier():
    print("[TEST] Running PCA, Whitening & Classification Tests...")
    np.random.seed(42)
    X = np.random.standard_normal((50, 20))
    
    X_c, mu = center_data(X)
    assert np.allclose(np.mean(X_c, axis=0), np.zeros(20), atol=1e-12), "Data centering failed."
    
    pca_res = pca_via_svd(X_c, n_components=10)
    assert pca_res["scores"].shape == (50, 10), "PCA score dimensions incorrect."
    
    white_res = compute_whitening(X_c)
    assert white_res["pca_cov_err"] < 1e-10, "PCA Whitening covariance not identity."
    assert white_res["zca_cov_err"] < 1e-10, "ZCA Whitening covariance not identity."
    
    A_under = np.random.standard_normal((10, 30))
    b_under = np.random.standard_normal(10)
    x_least_norm = least_norm_underdetermined_solve(A_under, b_under)
    assert np.allclose(A_under @ x_least_norm, b_under, atol=1e-12), "Least norm solve residual failed."
    
    X_tr = np.random.standard_normal((30, 50))
    Y_tr = np.random.standard_normal((30, 3))
    l2 = 1e-1
    _, W_dual = ridge_regression_dual(X_tr, Y_tr, l2_reg=l2)
    
    M_primal = X_tr.T @ X_tr + l2 * np.eye(50)
    P_p, L_p, U_p = lu_factorization(M_primal)
    RHS_primal = X_tr.T @ Y_tr
    W_primal = np.zeros_like(W_dual)
    for c in range(3):
        W_primal[:, c] = lu_solve(P_p, L_p, U_p, RHS_primal[:, c])
        
    assert np.allclose(W_dual, W_primal, atol=1e-10), "Dual vs Primal Ridge Regression weights mismatch."
    
    print("  => PCA, Whitening & Classification Tests PASSED!")

def run_all_tests():
    print("==================================================")
    print("      STARTING NUMERICAL LINALG TEST SUITE        ")
    print("==================================================")
    test_solvers()
    test_qr()
    test_eigen()
    test_svd()
    test_block_updates()
    test_pca_and_classifier()
    print("==================================================")
    print("         ALL UNIT TESTS PASSED SUCCESSFULLY!       ")
    print("==================================================")

if __name__ == "__main__":
    run_all_tests()
