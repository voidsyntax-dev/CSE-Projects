import numpy as np
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from svd import jacobi_svd, svd_reconstruction

def get_sample_image(shape=(64, 64)):
    """
    Generates a photographic-style synthetic grayscale image (smooth background, 
    objects with sharp edges, texture gradients) if no external image is provided.
    """
    m, n = shape
    Y, X = np.ogrid[:m, :n]
    
    # Background gradient
    img = 0.5 + 0.3 * np.sin(X / 10.0) * np.cos(Y / 10.0)
    
    # Add a circular feature (face / disc)
    center_y, center_x = m // 2, n // 2
    r2 = (X - center_x) ** 2 + (Y - center_y) ** 2
    mask = r2 < (min(m, n) // 3) ** 2
    img[mask] += 0.4
    
    # Add a diagonal bar / feature
    diag_mask = np.abs((X - Y)) < (min(m, n) // 10)
    img[diag_mask] -= 0.3
    
    # Normalize to [0, 1]
    img = (img - np.min(img)) / (np.max(img) - np.min(img))
    return img

def load_grayscale_image(path=None, shape=(64, 64)):
    """
    Loads an image from path as grayscale array resized to shape,
    or returns synthetic sample if path is None or not found.
    """
    if path and os.path.exists(path):
        try:
            from PIL import Image
            im = Image.open(path).convert('L')
            if shape:
                im = im.resize((shape[1], shape[0]))
            arr = np.array(im, dtype=float) / 255.0
            return arr
        except Exception as e:
            print(f"Could not load image at {path}: {e}. Falling back to sample image.")
    return get_sample_image(shape)

def rank_k_approx(U, S, Vt, k):
    """
    Computes rank-k approximation using the first k components of SVD:
    A_k = sum_{i=1}^k S[i] * U[:, i] @ Vt[i, :]
    """
    m = U.shape[0]
    n = Vt.shape[1]
    k_eff = min(k, len(S))
    
    A_k = np.zeros((m, n), dtype=float)
    for i in range(k_eff):
        s = S[i]
        for r in range(m):
            u_val = U[r, i] * s
            for c in range(n):
                A_k[r, c] += u_val * Vt[i, c]
    return A_k

def stored_parameters(m, n, k):
    """
    Counts stored parameters for rank-k approximation:
    U[:, :k]: m * k
    S[:k]: k
    Vt[:k, :]: k * n
    Total: k * (m + n + 1)
    """
    full_params = m * n
    compressed_params = k * (m + n + 1)
    ratio = compressed_params / full_params
    return {
        "m": m,
        "n": n,
        "k": k,
        "full_params": full_params,
        "compressed_params": compressed_params,
        "compression_ratio": ratio
    }

def frobenius_tail_error(S, k):
    """
    Computes theoretical Frobenius truncation error from singular value tail:
    ||A - A_k||_F = sqrt(sum_{i=k+1}^p S[i]^2)
    """
    p = len(S)
    if k >= p:
        return 0.0
    tail_sum_sq = np.sum(S[k:] ** 2)
    return np.sqrt(tail_sum_sq)
def run_image_demo(image_path=None, shape=(64, 64), ranks=[2, 5, 10, 20], save_plot=True):
    """
    Executes the full low-rank image demo:
    - Loads image
    - Computes rank-k approximations
    - Measures parameter counts & Frobenius tail errors vs empirical errors
    - Performs shuffled-pixel control experiment
    - Generates & saves summary plot
    """
    img = load_grayscale_image(image_path, shape)
    m, n = img.shape
    
    print(f"--- Low-Rank Image Approximation Demo ---")
    print(f"Image shape: {m} x {n} ({m*n} pixels)")
    
    # 1. Direct SVD on original image
    U, S, Vt = jacobi_svd(img)
    total_energy = np.sqrt(np.sum(S ** 2))
    
    results = []
    for k in ranks:
        img_k = rank_k_approx(U, S, Vt, k)
        emp_err = np.sqrt(np.sum((img - img_k) ** 2))
        tail_err = frobenius_tail_error(S, k)
        param_info = stored_parameters(m, n, k)
        
        results.append({
            "k": k,
            "approx": img_k,
            "empirical_error": emp_err,
            "tail_error": tail_err,
            "relative_error": emp_err / total_energy,
            "params": param_info["compressed_params"],
            "compression_ratio": param_info["compression_ratio"]
        })
        print(f"Rank {k:2d}: Emp Error = {emp_err:.6f}, Tail Error = {tail_err:.6f}, "
              f"Params = {param_info['compressed_params']} ({param_info['compression_ratio']*100:.1f}%)")
        
    # 2. Shuffled-pixel control experiment
    np.random.seed(42)
    shuffled_flat = img.flatten().copy()
    np.random.shuffle(shuffled_flat)
    img_shuffled = shuffled_flat.reshape(m, n)
    
    U_shuf, S_shuf, Vt_shuf = jacobi_svd(img_shuffled)
    
    shuffled_results = []
    for k in ranks:
        img_k_shuf = rank_k_approx(U_shuf, S_shuf, Vt_shuf, k)
        emp_err_shuf = np.sqrt(np.sum((img_shuffled - img_k_shuf) ** 2))
        tail_err_shuf = frobenius_tail_error(S_shuf, k)
        shuffled_results.append({
            "k": k,
            "approx": img_k_shuf,
            "empirical_error": emp_err_shuf,
            "tail_error": tail_err_shuf
        })
        
    # 3. Save visualization plot if requested
    if save_plot:
        fig, axes = plt.subplots(2, len(ranks) + 2, figsize=(3 * (len(ranks) + 2), 6))
        
        # Row 1: Original image & rank approximations
        axes[0, 0].imshow(img, cmap='gray')
        axes[0, 0].set_title("Original Image")
        axes[0, 0].axis('off')
        
        for idx, res in enumerate(results):
            axes[0, idx + 1].imshow(res["approx"], cmap='gray')
            axes[0, idx + 1].set_title(f"Rank {res['k']}\nRatio: {res['compression_ratio']*100:.1f}%")
            axes[0, idx + 1].axis('off')
            
        # Singular spectrum plot in top right
        axes[0, -1].semilogy(S / S[0], 'b-o', label='Original', markersize=3)
        axes[0, -1].semilogy(S_shuf / S_shuf[0], 'r--s', label='Shuffled', markersize=3)
        axes[0, -1].set_title("Singular Values (Norm)")
        axes[0, -1].set_xlabel("Index")
        axes[0, -1].set_ylabel("sigma_i / sigma_1")
        axes[0, -1].legend()
        axes[0, -1].grid(True)
        
        # Row 2: Shuffled original & shuffled rank approximations
        axes[1, 0].imshow(img_shuffled, cmap='gray')
        axes[1, 0].set_title("Shuffled Control")
        axes[1, 0].axis('off')
        
        for idx, res in enumerate(shuffled_results):
            axes[1, idx + 1].imshow(res["approx"], cmap='gray')
            axes[1, idx + 1].set_title(f"Shuffled Rank {res['k']}\nErr: {res['empirical_error']:.2f}")
            axes[1, idx + 1].axis('off')
            
        # Cumulative variance / error plot in bottom right
        cum_orig = np.cumsum(S ** 2) / np.sum(S ** 2)
        cum_shuf = np.cumsum(S_shuf ** 2) / np.sum(S_shuf ** 2)
        axes[1, -1].plot(cum_orig, 'b-o', label='Original', markersize=3)
        axes[1, -1].plot(cum_shuf, 'r--s', label='Shuffled', markersize=3)
        axes[1, -1].set_title("Cumulative Variance")
        axes[1, -1].set_xlabel("Rank k")
        axes[1, -1].set_ylabel("Energy Fraction")
        axes[1, -1].legend()
        axes[1, -1].grid(True)
        
        plt.tight_layout()
        out_filename = "image_reconstruction_demo.png"
        plt.savefig(out_filename, dpi=150)
        plt.close()
        print(f"Saved visualization to '{out_filename}'.")
        
    return {
        "original_svd": (U, S, Vt),
        "results": results,
        "shuffled_svd": (U_shuf, S_shuf, Vt_shuf),
        "shuffled_results": shuffled_results
    }

