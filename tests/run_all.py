"""
Minimal dependency-free test runner (pytest is not available in this
offline environment). Discovers test_*.py modules in this directory,
runs every test_ function, and provides a Flask test `client` fixture
to functions that request one via their first parameter name.
"""

import inspect
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TEST_MODULES = ["test_parser", "test_scoring", "test_ranking", "test_upload"]


def get_flask_client():
    import app as app_module
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def run():
    total = 0
    passed = 0
    failed = []

    for mod_name in TEST_MODULES:
        module = __import__(mod_name)
        test_funcs = [
            (name, obj) for name, obj in inspect.getmembers(module)
            if name.startswith("test_") and inspect.isfunction(obj)
        ]
        print(f"\n=== {mod_name} ({len(test_funcs)} tests) ===")

        for name, func in test_funcs:
            total += 1
            params = inspect.signature(func).parameters
            try:
                if "client" in params:
                    with get_flask_client() as client:
                        func(client)
                else:
                    func()
                print(f"  PASS  {name}")
                passed += 1
            except Exception:
                print(f"  FAIL  {name}")
                traceback.print_exc()
                failed.append(f"{mod_name}.{name}")

    print(f"\n{'='*50}")
    print(f"Results: {passed}/{total} passed")
    if failed:
        print("Failed tests:")
        for f in failed:
            print(f"  - {f}")
        sys.exit(1)
    else:
        print("All tests passed.")


if __name__ == "__main__":
    run()
