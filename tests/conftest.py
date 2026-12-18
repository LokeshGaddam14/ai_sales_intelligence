import os
import sys
import tempfile

# Offline by default: no real keys, throwaway database.
os.environ.setdefault("GROQ_API_KEY", "test-key")
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
