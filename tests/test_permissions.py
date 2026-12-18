
from functools import wraps

from flask import abort
from flask_login import current_user, login_required

from app.models import Branch, BranchMembership


ROLE_PERMISSIONS = {
    "owner": {
        "dashboard.view",
        "staff.manage",
        "branches.manage",
        "inventory.view",
        "inventory.manage",
        "sales.view",
        "sales.create",
        "sales.manage",
        "patients.view",
        "patients.manage",
        "prescriptions.view",
        "prescriptions.dispense",
        "suppliers.view",
        "suppliers.manage",
        "reports.view",
        "security.view",
    },

    "branch_manager": {
        "dashboard.view",
        "staff.manage",
        "inventory.view",
        "inventory.manage",
        "sales.view",
        "sales.create",
        "sales.manage",
        "patients.view",
        "patients.manage",
        "prescriptions.view",
        "prescriptions.dispense",
        "suppliers.view",
        "suppliers.manage",
        "reports.view",
    },

    "pharmacist": {
        "dashboard.view",
        "inventory.view",
        "sales.view",
        "sales.create",
        "patients.view",
        "patients.manage",
        "prescriptions.view",
        "prescriptions.dispense",
    },

    "cashier": {
        "dashboard.view",
        "sales.view",
        "sales.create",
    },

    "inventory_manager": {
        "dashboard.view",
        "inventory.view",
        "inventory.manage",
        "suppliers.view",
        "suppliers.manage",
    },
}


def get_active_branch(branch_id):
    """Return an active branch or None."""

    return Branch.query.filter_by(
        id=branch_id,
        is_active=True,
    ).first()


def get_branch_membership(branch_id):
    """Return the user's membership in an active branch."""

    if not current_user.is_authenticated:
        return None

    branch = get_active_branch(branch_id)

    if branch is None:
        return None

    return BranchMembership.query.filter_by(
        user_id=current_user.id,
        branch_id=branch.id,
    ).first()


def has_permission(permission, branch_id):
    """Check whether the current user has permission in a branch."""

    if not current_user.is_authenticated:
        return False

    # Always verify that the branch exists and is active first.
    branch = get_active_branch(branch_id)

    if branch is None:
        return False

    # Platform administrators have access only to active branches.
    if current_user.is_platform_admin:
        return True

    membership = BranchMembership.query.filter_by(
        user_id=current_user.id,
        branch_id=branch.id,
    ).first()

    if membership is None:
        return False

    allowed_permissions = ROLE_PERMISSIONS.get(
        membership.role, set()
    )

    return permission in allowed_permissions


def permission_required(permission):
    """Protect a route using a permission and branch ID."""

    def decorator(view_function):

        @wraps(view_function)
        @login_required
        def wrapped_view(*args, **kwargs):

            branch_id = kwargs.get("branch_id")

            if branch_id is None:
                abort(400)

            if not has_permission(permission, branch_id):
                abort(403)

            return view_function(*args, **kwargs)

        return wrapped_view

    return decorator
