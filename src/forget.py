"""Delete everything OpusFocus keeps about the signed-in user.

    OPUSFOCUS_USER=u-nino python -m src.forget          (PowerShell: $env:OPUSFOCUS_USER="u-nino"; python -m src.forget)

The user comes from the session (the environment), never from an argument, so nobody can delete someone else's data.
"""
import os
import sys

from .privacy import forget

if __name__ == "__main__":
    user = os.environ.get("OPUSFOCUS_USER")
    if not user:
        sys.exit("Not signed in: set OPUSFOCUS_USER.")
    for path, n in forget(user).items():
        print(f"{path}: removed {n}")
