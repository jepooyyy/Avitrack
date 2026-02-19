#!/usr/bin/env python
"""
Image Processing Dependency Validation Script
Validates all required modules for bird detection and image processing

Run: python scripts/validate_image_processing_dependencies.py
"""

import sys
import importlib

# Required modules and their import names
REQUIRED_MODULES = {
    'cv2': 'opencv-python',
    'numpy': 'numpy',
    'torch': 'torch',
    'torchvision': 'torchvision',
    'PIL': 'Pillow',
    'ultralytics': 'ultralytics',
    'sklearn': 'scikit-learn',
    'scipy': 'scipy',
    'yaml': 'PyYAML',
    'tqdm': 'tqdm',
}

# Optional modules
OPTIONAL_MODULES = {
    'roboflow': 'roboflow',
}

def check_module(module_name, package_name=None):
    """Check if a module can be imported"""
    try:
        importlib.import_module(module_name)
        return True, None
    except ImportError as e:
        return False, str(e)

def validate_dependencies():
    """Validate all image processing dependencies"""
    print("=" * 70)
    print("Image Processing Dependency Validation")
    print("=" * 70)
    print()
    
    all_ok = True
    missing_required = []
    missing_optional = []
    
    # Check required modules
    print("Required Modules:")
    print("-" * 70)
    for module_name, package_name in REQUIRED_MODULES.items():
        is_ok, error = check_module(module_name)
        status = "[OK]" if is_ok else "[MISSING]"
        print(f"  {status:12} {module_name:20} ({package_name})")
        if not is_ok:
            all_ok = False
            missing_required.append((module_name, package_name, error))
    
    print()
    print("Optional Modules:")
    print("-" * 70)
    for module_name, package_name in OPTIONAL_MODULES.items():
        is_ok, error = check_module(module_name)
        status = "[OK]" if is_ok else "[OPTIONAL MISSING]"
        print(f"  {status:20} {module_name:20} ({package_name})")
        if not is_ok:
            missing_optional.append((module_name, package_name, error))
    
    print()
    print("=" * 70)
    
    if all_ok:
        print("[SUCCESS] All required modules are installed!")
        print()
        print("Testing critical imports...")
        
        # Test critical imports
        try:
            import cv2
            print(f"  [OK] OpenCV version: {cv2.__version__}")
        except Exception as e:
            print(f"  [FAIL] OpenCV import failed: {e}")
            all_ok = False
        
        try:
            import torch
            print(f"  [OK] PyTorch version: {torch.__version__}")
        except Exception as e:
            print(f"  [FAIL] PyTorch import failed: {e}")
            all_ok = False
        
        try:
            from ultralytics import YOLO
            print(f"  [OK] Ultralytics imported successfully")
        except Exception as e:
            print(f"  [FAIL] Ultralytics import failed: {e}")
            all_ok = False
        
        try:
            from PIL import Image
            print(f"  [OK] Pillow imported successfully")
        except Exception as e:
            print(f"  [FAIL] Pillow import failed: {e}")
            all_ok = False
        
        if all_ok:
            print()
            print("[SUCCESS] All dependencies validated successfully!")
            print("   Image processing should work correctly.")
            return 0
    else:
        print("[ERROR] Missing required modules detected!")
        print()
        print("Installation commands:")
        print("-" * 70)
        if missing_required:
            print("Required modules:")
            for module_name, package_name, error in missing_required:
                print(f"  pip install {package_name}")
        if missing_optional:
            print("Optional modules:")
            for module_name, package_name, error in missing_optional:
                print(f"  pip install {package_name}")
        print()
        print("Or install all at once:")
        print("  pip install -r requirements-processing.txt")
        return 1
    
    return 1

if __name__ == "__main__":
    sys.exit(validate_dependencies())
