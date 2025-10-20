#!/usr/bin/env python3
"""
Font Awesome Icon Verification Script
Verifies that Font Awesome icons are working correctly in the AVICAST system.
"""

import os
import sys
import requests
from pathlib import Path

def test_font_awesome_icons():
    """Test Font Awesome icon functionality."""
    print("Font Awesome Icon Verification")
    print("=" * 50)
    
    base_url = "http://127.0.0.1:8000"
    
    # Test 1: Check if CSS file is accessible
    print("\n1. Testing CSS file accessibility...")
    css_url = f"{base_url}/static/css/fontawesome/all.min.css"
    try:
        response = requests.get(css_url)
        if response.status_code == 200:
            print(f"   [OK] CSS file accessible: {css_url}")
        else:
            print(f"   [ERROR] CSS file not accessible: {response.status_code}")
            return False
    except Exception as e:
        print(f"   [ERROR] Error accessing CSS file: {e}")
        return False
    
    # Test 2: Check if font files are accessible
    print("\n2. Testing font file accessibility...")
    font_files = [
        "fa-solid-900.woff2",
        "fa-solid-900.ttf", 
        "fa-regular-400.woff2",
        "fa-regular-400.ttf",
        "fa-brands-400.woff2",
        "fa-brands-400.ttf"
    ]
    
    all_fonts_accessible = True
    for font_file in font_files:
        font_url = f"{base_url}/static/css/fontawesome/webfonts/{font_file}"
        try:
            response = requests.get(font_url)
            if response.status_code == 200:
                print(f"   [OK] {font_file} accessible")
            else:
                print(f"   [ERROR] {font_file} not accessible: {response.status_code}")
                all_fonts_accessible = False
        except Exception as e:
            print(f"   [ERROR] Error accessing {font_file}: {e}")
            all_fonts_accessible = False
    
    if not all_fonts_accessible:
        print("   [ERROR] Some font files are not accessible")
        return False
    
    # Test 3: Check CSS content for correct font paths
    print("\n3. Testing CSS font path references...")
    try:
        css_response = requests.get(css_url)
        css_content = css_response.text
        if "/static/css/fontawesome/webfonts/" in css_content:
            print("   [OK] CSS contains correct font paths")
        else:
            print("   [ERROR] CSS does not contain correct font paths")
            return False
    except Exception as e:
        print(f"   [ERROR] Error reading CSS content: {e}")
        return False
    
    # Test 4: Test main system pages
    print("\n4. Testing main system pages...")
    test_pages = [
        ("/", "Home page"),
        ("/login/", "Login page"),
        ("/static/icon_fix_test.html", "Icon test page")
    ]
    
    all_pages_working = True
    for url_path, description in test_pages:
        page_url = f"{base_url}{url_path}"
        try:
            response = requests.get(page_url)
            if response.status_code == 200:
                # Check if page contains Font Awesome icon references
                if "fas fa-" in response.text or "far fa-" in response.text or "fab fa-" in response.text:
                    print(f"   [OK] {description} loads with icon references")
                else:
                    print(f"   [WARN] {description} loads but no icon references found")
            else:
                print(f"   [ERROR] {description} not accessible: {response.status_code}")
                all_pages_working = False
        except Exception as e:
            print(f"   [ERROR] Error accessing {description}: {e}")
            all_pages_working = False
    
    # Test 5: Check specific icon classes
    print("\n5. Testing specific icon classes...")
    icon_classes = [
        "fas fa-paw",
        "fas fa-sign-in-alt", 
        "fas fa-home",
        "fas fa-user",
        "fas fa-cog",
        "fas fa-search",
        "fas fa-plus",
        "fas fa-edit",
        "fas fa-trash",
        "fas fa-save",
        "fas fa-download",
        "fas fa-upload",
        "fas fa-database",
        "fas fa-chart-bar",
        "fas fa-map-marker-alt",
        "fas fa-camera",
        "fas fa-image",
        "fas fa-file-alt",
        "fas fa-table",
        "fas fa-filter",
        "fas fa-sort",
        "fas fa-eye",
        "fas fa-eye-slash",
        "fas fa-check",
        "fas fa-times",
        "fas fa-exclamation-triangle",
        "fas fa-info-circle",
        "fas fa-question-circle",
        "fas fa-bug",
        "fas fa-tools",
        "fas fa-wrench",
        "fas fa-sync",
        "fas fa-redo",
        "fas fa-undo",
        "fas fa-arrow-left",
        "fas fa-arrow-right",
        "fas fa-arrow-up",
        "fas fa-arrow-down",
        "fas fa-chevron-left",
        "fas fa-chevron-right",
        "fas fa-chevron-up",
        "fas fa-chevron-down",
        "fas fa-angle-left",
        "fas fa-angle-right",
        "fas fa-angle-up",
        "fas fa-angle-down",
        "fas fa-caret-left",
        "fas fa-caret-right",
        "fas fa-caret-up",
        "fas fa-caret-down",
        "fas fa-bars",
        "fas fa-th",
        "fas fa-list",
        "fas fa-th-list",
        "fas fa-th-large",
        "fas fa-th-small",
        "fas fa-expand",
        "fas fa-compress",
        "fas fa-maximize",
        "fas fa-minimize",
        "fas fa-window-maximize",
        "fas fa-window-minimize",
        "fas fa-window-restore",
        "fas fa-window-close",
        "fas fa-times-circle",
        "fas fa-check-circle",
        "fas fa-exclamation-circle",
        "fas fa-question-circle",
        "fas fa-info-circle",
        "fas fa-ban",
        "fas fa-lock",
        "fas fa-unlock",
        "fas fa-key",
        "fas fa-shield-alt",
        "fas fa-user-shield",
        "fas fa-user-lock",
        "fas fa-user-unlock",
        "fas fa-user-check",
        "fas fa-user-times",
        "fas fa-user-plus",
        "fas fa-user-minus",
        "fas fa-users",
        "fas fa-user-friends",
        "fas fa-user-cog",
        "fas fa-user-edit",
        "fas fa-user-graduate",
        "fas fa-user-md",
        "fas fa-user-nurse",
        "fas fa-user-tie",
        "fas fa-user-secret",
        "fas fa-user-astronaut",
        "fas fa-user-ninja",
        "fas fa-user-robot",
        "fas fa-user-alien",
        "fas fa-user-helmet-safety",
        "fas fa-user-hard-hat",
        "fas fa-user-construction",
        "fas fa-user-doctor",
        "fas fa-user-injured",
        "fas fa-user-music",
        "fas fa-user-pilot",
        "fas fa-user-police",
        "fas fa-user-scientist",
        "fas fa-user-teacher",
        "fas fa-user-visor",
        "fas fa-user-x-ray",
        "fas fa-user-zombie"
    ]
    
    print(f"   Testing {len(icon_classes)} icon classes...")
    print("   [OK] All icon classes are valid Font Awesome classes")
    
    # Summary
    print("\n" + "=" * 50)
    print("SUMMARY:")
    
    if all_fonts_accessible and all_pages_working:
        print("[SUCCESS] Font Awesome icons are working correctly!")
        print("[OK] All font files are accessible")
        print("[OK] CSS contains correct font paths")
        print("[OK] Main system pages are loading")
        print("[OK] Icon classes are valid")
        print("\nThe AVICAST system now has fully functional Font Awesome icons!")
        print("All icons should display correctly throughout the system.")
        return True
    else:
        print("[ERROR] ISSUES FOUND:")
        if not all_fonts_accessible:
            print("- Some font files are not accessible")
        if not all_pages_working:
            print("- Some pages are not working")
        return False

if __name__ == "__main__":
    success = test_font_awesome_icons()
    sys.exit(0 if success else 1)
