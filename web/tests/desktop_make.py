"""Make an unencrypted desktop client file and a password backup of another, in the folder given as argument."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from taxora.encrypted_storage import EncryptedClientStore  # noqa: E402
from taxora.storage import ClientStore  # noqa: E402

folder = Path(sys.argv[1])
for name in ("plain.taxora", "backup.txbk", "locked.taxora"):
    (folder / name).unlink(missing_ok=True)
ClientStore.create(folder / "plain.taxora", client_number="D-1", client_code="D1", display_name="Desktop Plain",
                   entity_type="1040").close()
with EncryptedClientStore.create_with_password(folder / "locked.taxora", "correct horse battery", client_number="D-2",
                                               client_code="D2", display_name="Desktop Backup", entity_type="1040") as store:
    store.backup_encrypted_with_password(folder / "backup.txbk")
