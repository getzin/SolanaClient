
---

## 4️⃣ `tests/test_env.py` (sanity check)

```python
# tests/test_env.py
"""Quick environment sanity checks for Solana + Solders + SPL."""

def main():
    print("=== Testing environment imports ===")

    try:
        from solana.rpc.api import Client  # noqa
        print("✔ solana.rpc.api.Client import OK")
    except Exception as e:
        print("❌ solana.rpc.api.Client import FAILED:", e)

    try:
        from solders.keypair import Keypair  # noqa
        from solders.pubkey import Pubkey   # noqa
        from solders.transaction import Transaction  # noqa
        print("✔ Solders Keypair/Pubkey/Transaction imports OK")
    except Exception as e:
        print("❌ Solders imports FAILED:", e)

    try:
        from spl.token.client import Token  # noqa
        from spl.token.constants import TOKEN_PROGRAM_ID  # noqa
        print("✔ SPL token client imports OK")
    except Exception as e:
        print("⚠️ SPL token client import FAILED (Tokens page may not work):", e)

    print("=== Done ===")


if __name__ == "__main__":
    main()
