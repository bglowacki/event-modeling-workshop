#!/usr/bin/env bash
set -euo pipefail
printf 'def fetch_user(users, user_id):\n    """The user with this id, or None."""\n    return users.get(user_id)\n' > users.py
printf 'from users import fetch_user\n\n\ndef test_fetch_user():\n    assert fetch_user({"u-1": "Ann"}, "u-1") == "Ann"\n' > test_users.py
