
from flask import render_template, request, abort
from flask_login import login_required, current_user

from app.dashboard import dashboard
from app.models import Branch, BranchMembership


@dashboard.route("/")
@login_required
def index():
    memberships = (
        BranchMembership.query
        .filter_by(user_id=current_user.id)
        .all()
    )

    branches = [membership.branch for membership in memberships]

    selected_id = request.args.get("branch", type=int)
    selected_branch = None

    if selected_id:
        selected_branch = next(
            (b for b in branches if b.id == selected_id), None
        )
        if selected_branch is None:
            abort(403)

    elif branches:
        selected_branch = branches[0]

    selected_role = None

    if selected_branch:
        membership = next(
            m for m in memberships
            if m.branch_id == selected_branch.id
        )
        selected_role = membership.role

    return render_template(
        "dashboard/index.html",
        branches=branches,
        selected_branch=selected_branch,
        selected_role=selected_role
    )
