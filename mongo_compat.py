"""Drop-in replacement for the parts of flask_mongoengine this app uses.

flask-mongoengine is unmaintained and does not work with Flask 3.x, which is
needed for security fixes. This keeps `db.Document`, `db.StringField`, ... and
`QuerySet.first_or_404()` / `get_or_404()` working on top of plain mongoengine.
"""
import mongoengine
from flask import abort
from mongoengine.errors import DoesNotExist, ValidationError
from mongoengine.queryset import QuerySet


class _QuerySet(QuerySet):
    def first_or_404(self, message=None):
        obj = self.first()
        if obj is None:
            abort(404, message)
        return obj

    def get_or_404(self, *args, **kwargs):
        try:
            return self.get(*args, **kwargs)
        except (DoesNotExist, ValidationError):
            abort(404)


class MongoEngine:
    def __init__(self, app=None):
        for name in dir(mongoengine):
            if name.endswith("Field") or name in ("EmbeddedDocument", "DynamicDocument"):
                setattr(self, name, getattr(mongoengine, name))

        class Document(mongoengine.Document):
            meta = {"abstract": True, "queryset_class": _QuerySet}

        self.Document = Document
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        settings = dict(app.config.get("MONGODB_SETTINGS") or {})
        mongoengine.connect(**settings)
        app.extensions["mongoengine"] = self
