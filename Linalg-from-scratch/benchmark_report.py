"""Benchmark and report script for the Linear Algebra from Scratch toolkit."""
import numpy as np
import time
from datetime import datetime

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
    incremental_log_det, woodbury_solve, cost_accounting_benchmark
)
from image_demo import run_image_demo
from pca_faces import (
    load_olivetti_faces_dataset, center_data, pca_via_svd,
    compute_whitening, least_norm_underdetermined_solve,
    ridge_regression_dual, nearest_centroid_classifier, run_face_classification_demo
)
def run_comprehensive_report():
    """Run comprehensive benchmark and validation report."""
    print("=" * 60)
    print("   LINEAR ALGEBRA FROM-SCRATCH TOOLKIT BENCHMARK REPORT")
    print(f"   Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    print("\n[1] Residuals & Orthogonality Validation")
    np.random.seed(42)
    A = np.random.standard_normal((8, 8))
    b = np.random.standard_normal(8)
    P, L, U = lu_factorization(A)
    x = lu_solve(P, L, U, b)
    residual = np.sqrt(np.sum((A @ x - b) ** 2))
    print(f"    LU Solve residual: {residual:.2e} (target: < 1e-10)")
    Q, R = householder_qr(A)
    orthog_err = np.max(np.abs(Q.T @ Q - np.eye(8)))
    print(f"    Householder Q orthogonality loss: {orthog_err:.2e} (target: < 1e-12)")
    
    print("\n[2] Condition Number")
    U_svd, S, Vt = jacobi_svd(A)
    cond_num = matrix_condition_number(S)
    cond_np = np.linalg.cond(A)
    print(f"    Jacobi SVD condition number: {cond_num:.4f}")
    print(f"    NumPy condition number:      {cond_np:.4f}")
    
    print("\n[3] Log Determinant (Cholesky)")
    A_spd = A @ A.T
    L_chol = cholesky_spd(A_spd)
    logdet_chol = cholesky_log_det(L_chol)
    logdet_np = np.log(np.linalg.det(A_spd))
    print(f"    Cholesky log determinant: {logdet_chol:.6f}")
    print(f"    NumPy log determinant:      {logdet_np:.6f}")
    
    print("\n[4] Singular-Value Tail Sum (Frobenius Error)")
    A_low = np.random.standard_normal((10, 6))
    U_full, S_full, Vt_full = jacobi_svd(A_low)
    total_energy = np.sqrt(np.sum(S_full ** 2))
    for k in [1, 3, 5]:
        tail_err = np.sqrt(np.sum(S_full[k:] ** 2))
        rel_err = tail_err / total_energy
        params_full = 60
        params_k = k * (10 + 6 + 1)
        ratio = params_k / params_full * 100
        print(f"    Rank {k}: tail error = {tail_err:.4f} ({rel_err*100:.2f}%), params = {params_k} ({ratio:.0f}% of full)")
    
    print("\n[5] Eigenvalue Convergence Diagnostics")
    D_test = np.diag([10.0, 5.0, 2.0, 1.0])
    V_test = np.eye(4)
    A_test = V_test @ D_test @ V_test.T
    pm_res = power_method(A_test)
    print(f"    Power method iterations to converge: {pm_res['iterations']}")
    print(f"    Final eigenvalue: {pm_res['eigenvalue']:.6f} (target: 10)")
    print(f"    Residual norm: {pm_res['residual']:.2e}")
    
    print("\n[6] Pseudo-Inverse (Moore-Penrose)")
    A_rect = np.random.standard_normal((5, 3))
    A_pinv = pseudo_inverse(A_rect)
    proj = A_rect @ A_pinv @ A_rect
    proj_err = np.max(np.abs(proj - A_rect))
    print(f"    A A^+ A residual error: {proj_err:.2e} (target: < 1e-10)")
    
    print("\n[7] Woodbury Identity Verification")
    n, k = 100, 5
    np.random.seed(42)
    diag_A = np.random.uniform(1, 5, n)
    U_w = np.random.standard_normal((n, k))
    V_w = np.random.standard_normal((k, n))
    b_w = np.random.standard_normal(n)
    M_dense = np.diag(diag_A) + U_w @ V_w
    x_dense = np.linalg.solve(M_dense, b_w)
    x_woodbury = woodbury_solve(diag_A, U_w, np.eye(k), V_w, b_w)
    diff = np.max(np.abs(x_dense - x_woodbury))
    print(f"    Woodbury vs Dense solution max error: {diff:.2e} (target: < 1e-8)")
    
    print("\n[8] Face Classification Accuracy")
    X, y = load_olivetti_faces_dataset()
    n_classes = 40
    np.random.seed(42)
    train_idx = np.random.choice(len(X), size=120, replace=False)
    test_idx = np.setdiff1d(np.arange(len(X)), train_idx)
    X_train, y_train = X[train_idx], y[train_idx]
    X_test, y_test = X[test_idx], y[test_idx]
    X_train_c, mu = center_data(X_train)
    X_test_c = X_test - mu
    pca_res = pca_via_svd(X_train_c, n_components=40)
    V40 = pca_res["loadings"]
    X_train_p = X_train_c @ V40
    X_test_p = X_test_c @ V40
    y_pred = nearest_centroid_classifier(X_train_p, y_train, X_test_p)
    acc = np.mean(y_pred == y_test) * 100
    print(f"    Nearest Centroid classifier (PCA 40-D): {acc:.2f}% accuracy")

if __name__ == "__main__":
    run_comprehensive_report()