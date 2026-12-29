"""Firm roles and guarded client-store access.

The model is deliberately small and explicit.  A firm has users with one of
four roles.  ``GuardedStore`` checks the user's permission before it calls the
underlying :class:`taxora.storage.ClientStore`, and passes the user's display
name as the audit actor for writes.  Existing ClientStore callers are
unchanged; they simply do not use this service layer.

No role can approve or file a return through this module; these checks only
control local draft, backup and audit operations.
"""

from __future__ import annotations
from taxora.diagnostics import DiagnosticError

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from taxora import backup as backup_module
from taxora.storage import ClientStore


class Permission(str, Enum):
    VIEW_DRAFT = "view_draft"
    VIEW_HISTORY = "view_history"
    VIEW_AUDIT = "view_audit"
    SAVE_DRAFT = "save_draft"
    AUTOSAVE_DRAFT = "autosave_draft"
    RESTORE_REVISION = "restore_revision"
    RECORD_AUDIT = "record_audit"
    MANAGE_CLIENT = "manage_client"
    BACKUP = "backup"
    RESTORE_BACKUP = "restore_backup"
    REVIEW_RETURN = "review_return"
    MANAGE_USERS = "manage_users"
    DELETE_CLIENT = "delete_client"


class Role(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    PREPARER = "preparer"
    REVIEWER = "reviewer"


_READ = frozenset({
    Permission.VIEW_DRAFT, Permission.VIEW_HISTORY, Permission.VIEW_AUDIT,
})
_PREPARER = _READ | frozenset({
    Permission.SAVE_DRAFT, Permission.AUTOSAVE_DRAFT, Permission.RECORD_AUDIT,
    Permission.MANAGE_CLIENT, Permission.BACKUP,
})
_REVIEWER = _READ | frozenset({
    Permission.RECORD_AUDIT, Permission.REVIEW_RETURN,
})
_ADMIN = (_PREPARER | _REVIEWER | frozenset({
    Permission.RESTORE_REVISION, Permission.RESTORE_BACKUP, Permission.MANAGE_USERS,
}))
_OWNER = frozenset(Permission)

ROLE_PERMISSIONS = {
    Role.OWNER: _OWNER,
    Role.ADMIN: _ADMIN,
    Role.PREPARER: _PREPARER,
    Role.REVIEWER: _REVIEWER,
}


class FirmAccessError(DiagnosticError):
    """Raised for an invalid firm user or role setup."""
    default_form = 'Firm access'
    default_fix = 'Supply a valid firm user, role or active flag as named in the message, then retry.'


class AccessDenied(PermissionError):
    """Raised when a user lacks a permission for an action."""

    def __init__(self, user_id: str, permission: Permission):
        self.user_id = user_id
        self.permission = permission
        super().__init__(
            f"User {user_id!r} does not have permission {permission.value}."
        )


@dataclass(frozen=True)
class FirmUser:
    user_id: str
    display_name: str
    role: Role
    active: bool = True

    def __post_init__(self):
        for field_name in ("user_id", "display_name"):
            value = getattr(self, field_name)
            if type(value) is not str or not value.strip() or "\0" in value:
                raise FirmAccessError(f"{field_name} must be nonempty text.")
        if not isinstance(self.role, Role):
            try:
                object.__setattr__(self, "role", Role(self.role))
            except ValueError:
                raise FirmAccessError("Unknown firm role.") from None
        if type(self.active) is not bool:
            raise FirmAccessError("active must be true or false.")

    @property
    def permissions(self) -> frozenset:
        return ROLE_PERMISSIONS[self.role]


class FirmAccess:
    """A firm's users and their role-based permission checks."""

    def __init__(self, users=()):
        self._users = {}
        for user in users:
            self.add_user(user)

    def add_user(self, user: FirmUser) -> FirmUser:
        if not isinstance(user, FirmUser):
            raise FirmAccessError("Add a FirmUser.")
        if user.user_id in self._users:
            raise FirmAccessError(f"Duplicate firm user {user.user_id!r}.")
        self._users[user.user_id] = user
        return user

    def deactivate_user(self, user_id: str) -> FirmUser:
        user = self._get(user_id)
        updated = FirmUser(user.user_id, user.display_name, user.role, active=False)
        self._users[user_id] = updated
        return updated

    def _get(self, user_id: str) -> FirmUser:
        if type(user_id) is not str or user_id not in self._users:
            raise FirmAccessError(f"Unknown firm user {user_id!r}.")
        return self._users[user_id]

    def user(self, user_id: str) -> FirmUser:
        return self._get(user_id)

    def can(self, user_id: str, permission: Permission) -> bool:
        try:
            user = self._get(user_id)
        except FirmAccessError:
            return False
        permission = Permission(permission)
        return user.active and permission in user.permissions

    def require(self, user_id: str, permission: Permission) -> FirmUser:
        permission = Permission(permission)
        user = self._get(user_id)
        if not user.active or permission not in user.permissions:
            raise AccessDenied(user_id, permission)
        return user


class GuardedStore:
    """Service-layer permission checks around an open ClientStore."""

    def __init__(self, store: ClientStore, firm: FirmAccess, user_id: str):
        if not isinstance(store, ClientStore):
            raise FirmAccessError("GuardedStore needs an open ClientStore.")
        if not isinstance(firm, FirmAccess):
            raise FirmAccessError("GuardedStore needs a FirmAccess.")
        self.store = store
        self.firm = firm
        self.user_id = user_id
        # Resolve now so an unknown or deactivated user fails immediately.
        self.firm.require(user_id, Permission.VIEW_DRAFT)

    def _require(self, permission: Permission) -> FirmUser:
        return self.firm.require(self.user_id, permission)

    @property
    def client(self) -> dict:
        self._require(Permission.VIEW_DRAFT)
        return self.store.client

    def get_draft(self, tax_year: int):
        self._require(Permission.VIEW_DRAFT)
        return self.store.get_draft(tax_year)

    def list_years(self):
        self._require(Permission.VIEW_DRAFT)
        return self.store.list_years()

    def history(self, tax_year: int):
        self._require(Permission.VIEW_HISTORY)
        return self.store.history(tax_year)

    def revision_history(self, tax_year: int):
        self._require(Permission.VIEW_HISTORY)
        return self.store.revision_history(tax_year)

    def get_revision(self, tax_year: int, revision: int):
        self._require(Permission.VIEW_HISTORY)
        return self.store.get_revision(tax_year, revision)

    def save_draft(self, tax_year: int, data: dict, *, expected_revision: int):
        user = self._require(Permission.SAVE_DRAFT)
        return self.store.save_draft(
            tax_year, data, expected_revision=expected_revision, actor=user.display_name
        )

    def autosave_draft(self, tax_year: int, data: dict, *, expected_revision: int):
        user = self._require(Permission.AUTOSAVE_DRAFT)
        return self.store.autosave_draft(
            tax_year, data, expected_revision=expected_revision, actor=user.display_name
        )

    def restore_revision(self, tax_year: int, revision: int, *, expected_revision: int):
        user = self._require(Permission.RESTORE_REVISION)
        return self.store.restore_revision(
            tax_year, revision, expected_revision=expected_revision, actor=user.display_name
        )

    def update_client(self, **changes):
        user = self._require(Permission.MANAGE_CLIENT)
        return self.store.update_client(_actor=user.display_name, **changes)

    def record_audit(self, action: str, detail: str = ""):
        user = self._require(Permission.RECORD_AUDIT)
        return self.store.record_audit(user.display_name, action, detail)

    def audit_entries(self):
        self._require(Permission.VIEW_AUDIT)
        return self.store.audit_entries()

    def backup(self, destination):
        user = self._require(Permission.BACKUP)
        result = self.store.backup(destination)
        self.store.record_audit(user.display_name, "backup", f"to {Path(destination).name}")
        return result

    def encrypted_backup(self, archive_path, key: bytes):
        user = self._require(Permission.BACKUP)
        manifest = backup_module.backup_store(self.store, archive_path, key)
        self.store.record_audit(user.display_name, "backup", f"to {Path(archive_path).name}")
        return manifest

    def restore_encrypted_backup(self, archive_path, destination, key: bytes, *,
                                 overwrite: bool = False):
        user = self._require(Permission.RESTORE_BACKUP)
        return backup_module.restore_store(
            archive_path, destination, key, actor=user.display_name, overwrite=overwrite
        )

    def transfer_identity(self, source_year: int, target_year: int, *,
                          expected_revision: int = 0):
        self._require(Permission.MANAGE_CLIENT)
        return self.store.transfer_identity(
            source_year, target_year, expected_revision=expected_revision
        )

    def close(self):
        self.store.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
