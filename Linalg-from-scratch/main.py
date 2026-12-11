#!/usr/bin/env python3
"""
Main entry point for the Linear Algebra from Scratch toolkit.
Run this script interactively to execute tests, benchmarks, image demo, or face classification.
"""
import sys

def run_tests():
    """Run the unit test suite."""
    from tests import run_all_tests
    run_all_tests()

def run_benchmark():
    """Run the benchmark report."""
    from benchmark_report import run_comprehensive_report
    run_comprehensive_report()

def run_image_demo():
    """Run the low-rank image approximation demo."""
    from image_demo import run_image_demo
    run_image_demo()

def run_face_classification():
    """Run the face classification experiment."""
    from pca_faces import run_face_classification_demo
    run_face_classification_demo()

def run_block_update_bench():
    """Run the block update cost accounting benchmark."""
    from block_updates import cost_accounting_benchmark
    result = cost_accounting_benchmark(n=200, k=5)
    print("\nBlock Update Cost Accounting Benchmark:")
    print(f"  n = {result['n']}, k = {result['k']}")
    print(f"  Dense solve time:     {result['t_dense']:.4f}s")
    print(f"  Woodbury solve time:  {result['t_woodbury']:.6f}s")
    print(f"  Speedup:              {result['speedup']:.2f}x")
    print(f"  FLOPs dense:          {result['flops_dense']:.2e}")
    print(f"  FLOPs Woodbury:       {result['flops_woodbury']:.2e}")
    print(f"  FLOPs ratio:          {result['flops_ratio']:.2f}x")

def main():
    """Main interactive menu."""
    print("=" * 60)
    print("    LINEAR ALGEBRA FROM-SCRATCH TOOLKIT")
    print("=" * 60)
    print("\nAvailable options:")
    print("  1. Run unit tests (validation)")
    print("  2. Run comprehensive benchmark report")
    print("  3. Run low-rank image approximation demo")
    print("  4. Run face classification experiment")
    print("  5. Run block update benchmark")
    print("  0. Exit")
    print()
    
    while True:
        try:
            choice = input("Enter choice (0-5): ").strip()
        except EOFError:
            break
            
        if choice == '0':
            break
        elif choice == '1':
            run_tests()
        elif choice == '2':
            run_benchmark()
        elif choice == '3':
            run_image_demo()
        elif choice == '4':
            run_face_classification()
        elif choice == '5':
            run_block_update_bench()
        else:
            print("Invalid choice. Please enter 0-5.")
        print()
    
    print("Goodbye!")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == 'test':
            run_tests()
        elif cmd == 'benchmark':
            run_benchmark()
        elif cmd == 'image':
            run_image_demo()
        elif cmd == 'face':
            run_face_classification()
        elif cmd == 'blockbench':
            run_block_update_bench()
        else:
            print(f"Unknown command: {cmd}")
    else:
        main()