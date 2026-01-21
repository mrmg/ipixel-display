#!/usr/bin/env python3
"""
Integration test for new iPIXEL display apps.
Tests that all apps are properly integrated without requiring hardware.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_app_structure():
    """Test that all apps have the required structure."""
    print("Testing app structure...")
    
    apps = [
        ('ipixel_display.focus_time_app', 'FocusTimeApp'),
        ('ipixel_display.ai_quota_app', 'AIQuotaApp'),
        ('ipixel_display.weather_app', 'WeatherApp'),
        ('ipixel_display.clock_app', 'ClockApp'),
    ]
    
    for module_name, class_name in apps:
        print(f"  Checking {class_name}...", end=' ')
        
        # Import module
        try:
            module = __import__(module_name, fromlist=[class_name])
            app_class = getattr(module, class_name)
        except Exception as e:
            print(f"❌ Import failed: {e}")
            return False
        
        # Check for required methods
        required_methods = ['__init__', 'run', 'display_once']
        for method in required_methods:
            if not hasattr(app_class, method):
                print(f"❌ Missing method: {method}")
                return False
        
        print("✅")
    
    return True

def test_menu_integration():
    """Test that menu system has all apps registered."""
    print("\nTesting menu integration...")
    
    try:
        from ipixel_display.menu import MenuSystem
        print("  Menu imports:", end=' ')
        
        # Check that imports are present
        import ipixel_display.menu as menu_module
        
        required_imports = [
            'FocusTimeApp',
            'AIQuotaApp', 
            'WeatherApp',
            'ClockApp'
        ]
        
        for imp in required_imports:
            if imp not in dir(menu_module):
                print(f"❌ Missing import: {imp}")
                return False
        
        print("✅")
        
    except Exception as e:
        print(f"❌ Menu integration failed: {e}")
        return False
    
    return True

def test_auto_mode_integration():
    """Test that auto mode has all apps integrated."""
    print("\nTesting auto mode integration...")
    
    try:
        from ipixel_display.auto_mode import AutoModeOrchestrator
        print("  Auto mode imports:", end=' ')
        
        # Check that imports are present
        import ipixel_display.auto_mode as auto_module
        
        required_imports = [
            'FocusTimeApp',
            'AIQuotaApp',
            'WeatherApp', 
            'ClockApp'
        ]
        
        for imp in required_imports:
            if imp not in dir(auto_module):
                print(f"❌ Missing import: {imp}")
                return False
        
        print("✅")
        
    except Exception as e:
        print(f"❌ Auto mode integration failed: {e}")
        return False
    
    return True

def test_file_syntax():
    """Test that all Python files compile correctly."""
    print("\nTesting file syntax...")
    
    files = [
        'src/ipixel_display/focus_time_app.py',
        'src/ipixel_display/ai_quota_app.py',
        'src/ipixel_display/weather_app.py',
        'src/ipixel_display/clock_app.py',
        'src/ipixel_display/menu.py',
        'src/ipixel_display/auto_mode.py',
    ]
    
    import py_compile
    
    for filepath in files:
        print(f"  Compiling {filepath}...", end=' ')
        try:
            py_compile.compile(filepath, doraise=True)
            print("✅")
        except Exception as e:
            print(f"❌ Syntax error: {e}")
            return False
    
    return True

def main():
    """Run all tests."""
    print("=" * 60)
    print("iPIXEL Display App Integration Tests")
    print("=" * 60)
    
    tests = [
        ("File Syntax", test_file_syntax),
        ("App Structure", test_app_structure),
        ("Menu Integration", test_menu_integration),
        ("Auto Mode Integration", test_auto_mode_integration),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n❌ {test_name} crashed: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    all_passed = all(result for _, result in results)
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✅ All tests passed!")
        print("=" * 60)
        return 0
    else:
        print("❌ Some tests failed")
        print("=" * 60)
        return 1

if __name__ == '__main__':
    sys.exit(main())
