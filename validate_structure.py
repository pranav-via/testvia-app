#!/usr/bin/env python3
"""
Validate project structure and file completeness.
This script checks that all required files exist and have reasonable content.
Does not require ML dependencies.
"""

import os
import ast
import yaml
from pathlib import Path
from typing import List, Dict, Set


def check_file_exists(path: str) -> bool:
    """Check if a file exists."""
    exists = os.path.exists(path)
    status = "✓" if exists else "✗"
    print(f"  {status} {path}")
    return exists


def check_file_not_empty(path: str) -> bool:
    """Check if a file is not empty."""
    if not os.path.exists(path):
        return False
    size = os.path.getsize(path)
    not_empty = size > 0
    status = "✓" if not_empty else "✗"
    print(f"  {status} {path} ({size} bytes)")
    return not_empty


def check_python_syntax(path: str) -> bool:
    """Check if a Python file has valid syntax."""
    if not os.path.exists(path):
        return False
    
    try:
        with open(path, 'r') as f:
            ast.parse(f.read())
        print(f"  ✓ {path} (valid Python syntax)")
        return True
    except SyntaxError as e:
        print(f"  ✗ {path} (syntax error: {e})")
        return False


def check_yaml_syntax(path: str) -> bool:
    """Check if a YAML file has valid syntax."""
    if not os.path.exists(path):
        return False
    
    try:
        with open(path, 'r') as f:
            yaml.safe_load(f)
        print(f"  ✓ {path} (valid YAML syntax)")
        return True
    except yaml.YAMLError as e:
        print(f"  ✗ {path} (YAML error: {e})")
        return False


def check_required_imports(path: str, imports: List[str]) -> Dict[str, bool]:
    """Check if a Python file contains required imports."""
    if not os.path.exists(path):
        return {imp: False for imp in imports}
    
    with open(path, 'r') as f:
        content = f.read()
    
    results = {}
    for imp in imports:
        found = imp in content
        results[imp] = found
        status = "✓" if found else "✗"
        print(f"    {status} {imp}")
    
    return results


def validate_project_structure():
    """Validate the complete project structure."""
    print("="*70)
    print("Project Structure Validation")
    print("="*70)
    
    all_passed = True
    
    # Check required files
    print("\n1. Checking required files exist...")
    required_files = [
        "requirements.txt",
        "README.md",
        "configs/finetune.yaml",
        "src/__init__.py",
        "src/train_finetune.py",
        "src/sharpness/__init__.py",
        "src/sharpness/hessian_tracker.py",
        "src/sharpness/metrics.py",
        "src/utils/__init__.py",
        "src/utils/logging.py",
        "test_smoke.py",
    ]
    
    files_exist = True
    for f in required_files:
        if not check_file_exists(f):
            files_exist = False
            all_passed = False
    
    # Check files are not empty
    print("\n2. Checking files are not empty...")
    for f in required_files:
        if not check_file_not_empty(f):
            all_passed = False
    
    # Check Python syntax
    print("\n3. Checking Python syntax...")
    python_files = [
        "src/__init__.py",
        "src/train_finetune.py",
        "src/sharpness/__init__.py",
        "src/sharpness/hessian_tracker.py",
        "src/sharpness/metrics.py",
        "src/utils/__init__.py",
        "src/utils/logging.py",
        "test_smoke.py",
    ]
    
    for f in python_files:
        if not check_python_syntax(f):
            all_passed = False
    
    # Check YAML syntax
    print("\n4. Checking YAML syntax...")
    yaml_files = ["configs/finetune.yaml"]
    for f in yaml_files:
        if not check_yaml_syntax(f):
            all_passed = False
    
    # Check key classes and functions exist
    print("\n5. Checking key components exist in code...")
    
    # Hessian tracker
    print("  src/sharpness/hessian_tracker.py:")
    hessian_imports = check_required_imports(
        "src/sharpness/hessian_tracker.py",
        ["class HessianTracker", "def _hessian_vector_product", 
         "def _hutchinson_trace", "def _power_iteration", "def _lanczos"]
    )
    if not all(hessian_imports.values()):
        all_passed = False
    
    # Metrics
    print("  src/sharpness/metrics.py:")
    metrics_imports = check_required_imports(
        "src/sharpness/metrics.py",
        ["class SharpnessMetrics", "class AdamDiagnostics", 
         "class EdgeOfStabilityMetrics", "def compute_gradient_norm"]
    )
    if not all(metrics_imports.values()):
        all_passed = False
    
    # Logging
    print("  src/utils/logging.py:")
    logging_imports = check_required_imports(
        "src/utils/logging.py",
        ["class EOSLogger", "def setup_logging", "class MetricTracker"]
    )
    if not all(logging_imports.values()):
        all_passed = False
    
    # Training module
    print("  src/train_finetune.py:")
    training_imports = check_required_imports(
        "src/train_finetune.py",
        ["class LLMFinetuneModule", "class TrainingConfig", 
         "def train", "def configure_optimizers"]
    )
    if not all(training_imports.values()):
        all_passed = False
    
    # Check configuration structure
    print("\n6. Checking configuration structure...")
    try:
        with open("configs/finetune.yaml", 'r') as f:
            config = yaml.safe_load(f)
        
        required_sections = ["model", "dataset", "training", "optimizer", 
                           "scheduler", "sharpness", "eos", "logging", "trainer"]
        
        sections_present = True
        for section in required_sections:
            if section not in config:
                print(f"  ✗ Missing section: {section}")
                sections_present = False
                all_passed = False
            else:
                print(f"  ✓ Section present: {section}")
    except Exception as e:
        print(f"  ✗ Error reading config: {e}")
        all_passed = False
    
    # Check README completeness
    print("\n7. Checking README.md completeness...")
    try:
        with open("README.md", 'r') as f:
            readme_content = f.read().lower()
        
        required_sections = [
            "installation", "quick start", "configuration", 
            "edge-of-stability", "hessian", "metrics"
        ]
        
        readme_complete = True
        for section in required_sections:
            if section in readme_content:
                print(f"  ✓ README mentions: {section}")
            else:
                print(f"  ✗ README missing: {section}")
                readme_complete = False
                all_passed = False
    except Exception as e:
        print(f"  ✗ Error reading README: {e}")
        all_passed = False
    
    # Summary
    print("\n" + "="*70)
    print("Validation Summary")
    print("="*70)
    
    if all_passed:
        print("✓ ALL CHECKS PASSED - Project structure is complete!")
        print("\nNext steps:")
        print("1. Install dependencies: pip install -r requirements.txt")
        print("2. Run smoke tests: python test_smoke.py")
        print("3. Run training: python src/train_finetune.py --config configs/finetune.yaml")
    else:
        print("✗ SOME CHECKS FAILED - Please review the output above")
    
    print("="*70)
    
    return all_passed


if __name__ == "__main__":
    import sys
    success = validate_project_structure()
    sys.exit(0 if success else 1)