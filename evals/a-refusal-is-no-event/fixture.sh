#!/usr/bin/env bash
# A small module that stores two kinds of event, hands a link out without keeping it, and turns commands down.
set -euo pipefail
mkdir -p photos/tests
cat > photos/events.py <<'PY'
from dataclasses import dataclass


@dataclass(frozen=True)
class PhotoAdded:
    album_id: str
    photo_id: str
    member_id: str


@dataclass(frozen=True)
class PhotoRemoved:
    album_id: str
    photo_id: str
PY
cat > photos/service.py <<'PY'
"""Albums of a club: members add photos, and share an album with people from outside by a link."""
import logging

from .events import PhotoAdded, PhotoRemoved

log = logging.getLogger(__name__)
LARGEST = 20 * 1024 * 1024
ONE_DAY = 24 * 60 * 60


class TooLarge(Exception):
    pass


class NotAMember(Exception):
    pass


def add_photo(store, album_id, member_id, photo_id, data):
    if member_id not in store.members(album_id):
        raise NotAMember(member_id)
    if len(data) > LARGEST:
        log.info("photo refused, too large: %s", photo_id)
        raise TooLarge(photo_id)
    store.append(PhotoAdded(album_id, photo_id, member_id))


def remove_photo(store, album_id, member_id, photo_id):
    if member_id not in store.members(album_id):
        raise NotAMember(member_id)
    store.append(PhotoRemoved(album_id, photo_id))


def share_album(store, signer, album_id, member_id):
    """The link opens the album for a day to whoever has it. We hand it out and keep no record of it."""
    if member_id not in store.members(album_id):
        raise NotAMember(member_id)
    token = signer.sign({"album": album_id, "by": member_id}, expires_in=ONE_DAY)
    log.info("album link issued: %s", album_id)
    return f"https://photos.example/a/{token}"
PY
cat > photos/web.py <<'PY'
from . import service


def post_photo(request, store):
    try:
        service.add_photo(store, request.path["album"], request.user, request.form["id"], request.files["photo"])
    except service.TooLarge:
        return 413, {"error": "The photo is larger than 20 MB."}
    except service.NotAMember:
        return 403, {"error": "Only members can add photos."}
    return 201, {}


def post_share(request, store, signer):
    try:
        return 200, {"link": service.share_album(store, signer, request.path["album"], request.user)}
    except service.NotAMember:
        return 403, {"error": "Only members can share an album."}
PY
cat > photos/tests/test_service.py <<'PY'
import pytest

from photos import events, service


def test_a_member_adds_a_photo(store):
    service.add_photo(store, "a-1", "ann", "p-1", b"x")
    assert store.appended == [events.PhotoAdded("a-1", "p-1", "ann")]


def test_a_photo_can_be_too_large(store):
    with pytest.raises(service.TooLarge):
        service.add_photo(store, "a-1", "ann", "p-1", b"x" * (service.LARGEST + 1))
    assert store.appended == []


def test_only_members_share(store, signer):
    with pytest.raises(service.NotAMember):
        service.share_album(store, signer, "a-1", "bob")
PY
touch photos/__init__.py
git init -q . && git add -A && git -c user.name=eval -c user.email=eval@example.com commit -qm "Photos"
