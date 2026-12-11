import numpy as np
from svd import jacobi_svd, pseudo_inverse
from solvers import lu_factorization, lu_solve, cholesky_spd

def load_olivetti_faces_dataset():
    try:
        from sklearn.datasets import fetch_olivetti_faces
        faces = fetch_olivetti_faces(shuffle=False, random_state=42)
        X = faces.data.astype(float)
        y = faces.target
        print(f"Successfully loaded Olivetti faces dataset: X={X.shape}, y={y.shape}")
        return X, y
    except Exception as e:
        print(f"Could not load sklearn Olivetti faces dataset ({e}). Generating synthetic faces.")
        np.random.seed(42)
        n_samples, n_features, n_classes = 400, 4096, 40
        X = np.zeros((n_samples, n_features), dtype=float)
        y = np.zeros(n_samples, dtype=int)
        subject_bases = np.random.standard_normal((n_classes, n_features))
        for c in range(n_classes):
            base = subject_bases[c]
            for i in range(10):
                idx = c * 10 + i
                noise = 0.2 * np.random.standard_normal(n_features)
                X[idx] = base + noise
                y[idx] = c
        X = (X - np.min(X)) / (np.max(X) - np.min(X))
        return X, y

def center_data(X):
    mu = np.mean(X, axis=0)
    X_centered = X - mu
    return X_centered, mu

def pca_via_svd(X_centered, n_components=None):
    N, D = X_centered.shape
    U, S, Vt = jacobi_svd(X_centered)
    V = Vt.T
    if n_components is not None:
        U = U[:, :n_components]
        S = S[:n_components]
        V = V[:, :n_components]
    eigenvalues = (S ** 2) / (N - 1)
    total_var = np.sum((X_centered ** 2)) / (N - 1)
    var_explained = eigenvalues / total_var
    scores = X_centered @ V
    return {
        "scores": scores,
        "loadings": V,
        "singular_values": S,
        "eigenvalues": eigenvalues,
        "variance_explained": var_explained
    }

def compute_whitening(X_centered, rtol=1e-10):
    N, D = X_centered.shape
    U, S, Vt = jacobi_svd(X_centered)
    V = Vt.T
    max_s = S[0]
    thresh = rtol * max_s
    k = np.sum(S > thresh)
    Vk = V[:, :k]
    Sk = S[:k]
    scale = np.sqrt(N - 1.0)
    inv_S = scale / Sk
    X_pca_white = (X_centered @ Vk) * inv_S
    X_zca_white = X_pca_white @ Vk.T
    cov_pca = (X_pca_white.T @ X_pca_white) / (N - 1.0)
    cov_zca = (X_zca_white.T @ X_zca_white) / (N - 1.0)
    diff_pca_eye = np.max(np.abs(cov_pca - np.eye(k)))
    diff_zca_eye = np.max(np.abs(cov_zca - np.eye(D)))
    return {
        "X_pca_white": X_pca_white,
        "X_zca_white": X_zca_white,
        "cov_pca": cov_pca,
        "cov_zca": cov_zca,
        "pca_cov_err": diff_pca_eye,
        "zca_cov_err": diff_zca_eye
    }

def least_norm_underdetermined_solve(A, b):
    m, n = A.shape
    if m > n:
        raise ValueError("System is overdetermined. Use least squares instead.")
    A_pinv = pseudo_inverse(A)
    x = A_pinv @ b
    return x

def ridge_regression_dual(X_train, Y_train, l2_reg=1e-3):
    N, D = X_train.shape
    K = Y_train.shape[1] if Y_train.ndim > 1 else 1
    K_mat = X_train @ X_train.T + l2_reg * np.eye(N)
    P, L, U = lu_factorization(K_mat)
    if Y_train.ndim == 1:
        A_coef = lu_solve(P, L, U, Y_train)
        W = X_train.T @ A_coef
        return A_coef, W
    else:
        A_coef = np.zeros((N, K), dtype=float)
        for c in range(K):
            A_coef[:, c] = lu_solve(P, L, U, Y_train[:, c])
        W = X_train.T @ A_coef
        return A_coef, W

def nearest_centroid_classifier(X_train, y_train, X_test):
    classes = np.unique(y_train)
    centroids = {}
    for c in classes:
        mask = (y_train == c)
        centroids[c] = np.mean(X_train[mask], axis=0)
    preds = []
    for i in range(len(X_test)):
        x_i = X_test[i]
        best_c = None
        best_dist = float('inf')
        for c, mu_c in centroids.items():
            dist = np.sqrt(np.sum((x_i - mu_c) ** 2))
            if dist < best_dist:
                best_dist = dist
                best_c = c
        preds.append(best_c)
    return np.array(preds)

def run_face_classification_demo(n_train_per_person=6, l2_reg=1e-2):
    X, y = load_olivetti_faces_dataset()
    n_samples, n_features = X.shape
    n_classes = len(np.unique(y))
    train_idx, test_idx = [], []
    for c in range(n_classes):
        c_indices = np.where(y == c)[0]
        train_idx.extend(c_indices[:n_train_per_person])
        test_idx.extend(c_indices[n_train_per_person:])
    train_idx, test_idx = np.array(train_idx), np.array(test_idx)
    X_train, y_train = X[train_idx], y[train_idx]
    X_test, y_test = X[test_idx], y[test_idx]
    print(f"Train samples: {len(X_train)}, Test samples: {len(X_test)}")
    X_train_centered, mu_train = center_data(X_train)
    X_test_centered = X_test - mu_train
    whitening_res = compute_whitening(X_train_centered)
    print(f"PCA Whitening Covariance max diff from Identity: {whitening_res['pca_cov_err']:.2e}")
    print(f"ZCA Whitening Covariance max diff from Identity: {whitening_res['zca_cov_err']:.2e}")
    y_pred_nc_raw = nearest_centroid_classifier(X_train, y_train, X_test)
    acc_nc_raw = np.mean(y_pred_nc_raw == y_test) * 100.0
    pca_res = pca_via_svd(X_train_centered, n_components=40)
    V_40 = pca_res["loadings"]
    X_train_pca = X_train_centered @ V_40
    X_test_pca = X_test_centered @ V_40
    y_pred_nc_pca = nearest_centroid_classifier(X_train_pca, y_train, X_test_pca)
    acc_nc_pca = np.mean(y_pred_nc_pca == y_test) * 100.0
    Y_train_onehot = np.zeros((len(y_train), n_classes), dtype=float)
    for i, label in enumerate(y_train):
        Y_train_onehot[i, label] = 1.0
    _, W_ridge = ridge_regression_dual(X_train_centered, Y_train_onehot, l2_reg=l2_reg)
    scores_test = X_test_centered @ W_ridge
    y_pred_ridge = np.argmax(scores_test, axis=1)
    acc_ridge = np.mean(y_pred_ridge == y_test) * 100.0
    conf_matrix = np.zeros((n_classes, n_classes), dtype=int)
    for true_l, pred_l in zip(y_test, y_pred_ridge):
        conf_matrix[true_l, pred_l] += 1
    print(f"Nearest Centroid (Raw Space 4096-D): {acc_nc_raw:.2f}%")
    print(f"Nearest Centroid (PCA 40-D Space):    {acc_nc_pca:.2f}%")
    print(f"Dual Ridge Regression (N x N solve): {acc_ridge:.2f}%")
    return {"acc_nc_raw": acc_nc_raw, "acc_nc_pca": acc_nc_pca, "acc_ridge": acc_ridge, "confusion_matrix": conf_matrix}
