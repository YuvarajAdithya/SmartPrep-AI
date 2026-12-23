"""Student controls and derived learning profiles."""

from flask import Blueprint, abort, g, jsonify

from .accounts import data
from .auth import check_origin, require_session
from .learning_intelligence import STYLES, profile, rebuild
from .models import LearningConsent, now

learning = Blueprint("learning", __name__)
learning.before_request(check_origin)


def state():
    return jsonify(csrf_token=g.csrf, **profile(g.db, g.user_id))


@learning.get("")
@require_session(role="student")
def get_profile():
    return state()


@learning.post("/refresh")
@require_session(role="student")
def refresh():
    rebuild(g.db, g.user_id)
    return state()


@learning.put("/preferences")
@require_session(role="student")
def preferences():
    body = data("personalized_analysis", "teaching_style")
    if (
        not body
        or ("personalized_analysis" in body and type(body["personalized_analysis"]) is not bool)
        or ("teaching_style" in body and body["teaching_style"] not in STYLES)
    ):
        abort(400, description="Choose a valid learning preference")
    consent = g.db.get(LearningConsent, g.user_id)
    if consent is None:
        consent = LearningConsent(
            user_id=g.user_id, personalized_analysis=False, teaching_style="guided"
        )
        g.db.add(consent)
    for key, value in body.items():
        setattr(consent, key, value)
    consent.updated_at = now()
    g.db.flush()
    rebuild(g.db, g.user_id)
    return state()
