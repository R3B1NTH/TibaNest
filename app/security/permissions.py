
import pytest

from flask_login import login_user
from werkzeug.exceptions import Forbidden

from config import Config
from app import create_app
from app.extensions import db
from app.models import Business, Branch, User, BranchMembership
from app.security.permissions import has_permission, permission_required


@pytest.fixture
def app(tmp_path, monkeypatch):
    test_database = (tmp_path / "test.db").as_posix()

    monkeypatch.setattr(
        Config,
        "SQLALCHEMY_DATABASE_URI",
        f"sqlite:///{test_database}",
    )

    app = create_app()

    app.config.update(
        TESTING=True,
        SECRET_KEY="test-secret-key-that-is-long-enough",
        WTF_CSRF_ENABLED=False,
    )

    with app.app_context():
        db.create_all()

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def pharmacy_setup(app):
    with app.app_context():
        business = Business(name="Test Pharmacy")
        db.session.add(business)
        db.session.flush()

        branch1 = Branch(
            business_id=business.id,
            name="Branch One",
        )

        branch2 = Branch(
            business_id=business.id,
            name="Branch Two",
        )

        db.session.add_all([branch1, branch2])
        db.session.flush()

        owner = User(
            full_name="Test Owner",
            email="owner@example.test",
            password_hash="test-only-placeholder",
        )

        cashier = User(
            full_name="Test Cashier",
            email="cashier@example.test",
            password_hash="test-only-placeholder",
        )

        outsider = User(
            full_name="Test Outsider",
            email="outsider@example.test",
            password_hash="test-only-placeholder",
        )

        admin = User(
            full_name="Test Admin",
            email="admin@example.test",
            password_hash="test-only-placeholder",
            is_platform_admin=True,
        )

        db.session.add_all([owner, cashier, outsider, admin])
        db.session.flush()

        db.session.add_all([
            BranchMembership(
                user_id=owner.id,
                branch_id=branch1.id,
                role="owner",
            ),
            BranchMembership(
                user_id=cashier.id,
                branch_id=branch1.id,
                role="cashier",
            ),
            BranchMembership(
                user_id=outsider.id,
                branch_id=branch2.id,
                role="pharmacist",
            ),
        ])

        db.session.commit()

        return {
            "owner_id": owner.id,
            "cashier_id": cashier.id,
            "outsider_id": outsider.id,
            "admin_id": admin.id,
            "branch1_id": branch1.id,
            "branch2_id": branch2.id,
        }


def authenticate(app, user_id):
    user = db.session.get(User, user_id)
    login_user(user)


def test_owner_can_manage_inventory(app, pharmacy_setup):
    with app.test_request_context():
        authenticate(app, pharmacy_setup["owner_id"])

        assert has_permission(
            "inventory.manage",
            pharmacy_setup["branch1_id"],
        ) is True


def test_cashier_cannot_manage_inventory(app, pharmacy_setup):
    with app.test_request_context():
        authenticate(app, pharmacy_setup["cashier_id"])

        assert has_permission(
            "inventory.manage",
            pharmacy_setup["branch1_id"],
        ) is False


def test_user_cannot_access_another_branch(app, pharmacy_setup):
    with app.test_request_context():
        authenticate(app, pharmacy_setup["outsider_id"])

        assert has_permission(
            "patients.view",
            pharmacy_setup["branch1_id"],
        ) is False


def test_inactive_branch_is_rejected(app, pharmacy_setup):
    with app.app_context():
        branch = db.session.get(
            Branch,
            pharmacy_setup["branch2_id"],
        )
        branch.is_active = False
        db.session.commit()

    with app.test_request_context():
        authenticate(app, pharmacy_setup["outsider_id"])

        assert has_permission(
            "dashboard.view",
            pharmacy_setup["branch2_id"],
        ) is False


def test_permission_decorator_rejects_unauthorized_user(
    app,
    pharmacy_setup,
):
    @permission_required("inventory.manage")
    def protected_inventory(branch_id):
        return "Access granted"

    with app.test_request_context():
        authenticate(app, pharmacy_setup["cashier_id"])

        with pytest.raises(Forbidden):
            protected_inventory(
                branch_id=pharmacy_setup["branch1_id"]
            )


def test_platform_admin_cannot_access_inactive_branch(
    app,
    pharmacy_setup,
):
    with app.app_context():
        branch = db.session.get(
            Branch,
            pharmacy_setup["branch2_id"],
        )
        branch.is_active = False
        db.session.commit()

    with app.test_request_context():
        authenticate(app, pharmacy_setup["admin_id"])

        assert has_permission(
            "dashboard.view",
            pharmacy_setup["branch2_id"],
        ) is False
