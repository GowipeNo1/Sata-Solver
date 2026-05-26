import sys
import os
import argparse

# Ensure parent directory is in python path to import scheduler
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from benchmarks.scalability_suite import ScalabilitySuite
from benchmarks.benchmark_matrix import BenchmarkMatrix
from benchmarks.historical_tracker import HistoricalTracker
from benchmarks.benchmark_reports import BenchmarkReports

def main():
    parser = argparse.ArgumentParser(description="🏛️ Institutional Scheduler Performance Benchmarking Laboratory 🏛️")
    parser.add_argument("--run-scalability", action="store_true", help="Runs the scalability sweep against all sizing profiles.")
    parser.add_argument("--run-matrix", action="store_true", help="Runs the solver configuration tuning grid search.")
    parser.add_argument("--check-regressions", action="store_true", help="Compares the latest metrics against the baseline and prints alarms.")
    parser.add_argument("--all", action="store_true", help="Runs all scalability suites, parameter matrices, and regression checks.")
    
    args = parser.parse_args()
    
    if not (args.run_scalability or args.run_matrix or args.check_regressions or args.all):
        parser.print_help()
        sys.exit(0)

    tracker = HistoricalTracker()
    suite = ScalabilitySuite()
    
    scalability_results = None
    matrix_results = None
    
    # 1. Run Scalability Sweep
    if args.run_scalability or args.all:
        print("\n[BENCHMARK] Executing scalability profiling sweep...")
        scalability_results = suite.run_all()
        
    # 2. Run Configuration Matrix
    if args.run_matrix or args.all:
        matrix = BenchmarkMatrix(target_profile="MID")
        matrix_results = matrix.execute_grid_search()
        
    # 3. Save telemetry and update database
    if scalability_results:
        print("\n[BENCHMARK] Compiling metrics & archiving run to database...")
        tracker.save_run(scalability_results, matrix_results)
        
    # 4. Render Telemetry Reports & Dashboard
    history = tracker.load_history()
    reporter = BenchmarkReports(history)
    
    if args.run_scalability or args.all:
        # Print rich ASCII Dashboard to stdout
        print("\n" + reporter.render_ascii_dashboard())
        
        # Export Markdown report to local file
        report_md = reporter.compile_markdown_report()
        report_path = "benchmarks/comparative_report.md"
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report_md)
        print(f"[BENCHMARK] Comparative Markdown report successfully exported to {report_path}")

    # 5. Check Regressions
    if args.check_regressions or args.all:
        print("\n[BENCHMARK] Running historical regression checks...")
        analysis = tracker.analyze_regressions()
        if analysis["has_regression"]:
            print("==========================================================================")
            print("⚠️  REGRESSION PROTECTION WARNINGS DETECTED ⚠️")
            print("==========================================================================")
            for alert in analysis["alerts"]:
                print(f"  {alert}")
            print("==========================================================================\n")
        else:
            print("[BENCHMARK] Excellent! No performance regressions detected compared to baseline.")

if __name__ == "__main__":
    main()
