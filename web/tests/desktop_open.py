"""Open a client file exported by the web app with the desktop code (path given as argument)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from taxora.encrypted_storage import EncryptedClientStore  # noqa: E402

with EncryptedClientStore.open_with_password(sys.argv[1], "correct horse battery") as store:
    assert store.client["client_number"] == "C-100"
    assert store.get_draft(2025)["data"]["screens"]["1040"]["1040:p1:1z"] == "abc"  # saved as typed and flagged, as on the desktop
print("   desktop opens the exported web client file")
