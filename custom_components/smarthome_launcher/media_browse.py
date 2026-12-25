"""BrowseMedia tree builder for Smart Home Launcher MediaPlayer."""

from __future__ import annotations

from typing import Any

from homeassistant.components.media_player import (
    BrowseError,
    BrowseMedia,
    MediaClass,
    MediaType,
)

from .const import DOMAIN

_BrowseCat = tuple[str, str, MediaClass, MediaType, MediaClass, MediaType]
_BrowseSection = tuple[str, str, MediaClass, MediaType, tuple[_BrowseCat, ...]]

_HUB_CHILDREN: tuple[_BrowseCat, ...] = (
    (
        "continue_watching",
        "Continue Watching",
        MediaClass.DIRECTORY,
        MediaType.VIDEO,
        MediaClass.VIDEO,
        MediaType.VIDEO,
    ),
    (
        "cinema",
        "Cinema",
        MediaClass.DIRECTORY,
        MediaType.MOVIE,
        MediaClass.MOVIE,
        MediaType.MOVIE,
    ),
    (
        "youtube",
        "YouTube / Video",
        MediaClass.DIRECTORY,
        MediaType.VIDEO,
        MediaClass.VIDEO,
        MediaType.VIDEO,
    ),
    (
        "live_tv",
        "Live TV",
        MediaClass.DIRECTORY,
        MediaType.CHANNELS,
        MediaClass.CHANNEL,
        MediaType.CHANNEL,
    ),
)

_MUSIC_CHILDREN: tuple[_BrowseCat, ...] = (
    (
        "library",
        "Library",
        MediaClass.DIRECTORY,
        MediaType.MUSIC,
        MediaClass.TRACK,
        MediaType.MUSIC,
    ),
    (
        "liked",
        "Liked",
        MediaClass.DIRECTORY,
        MediaType.MUSIC,
        MediaClass.TRACK,
        MediaType.MUSIC,
    ),
    (
        "radio",
        "Radio",
        MediaClass.DIRECTORY,
        MediaType.MUSIC,
        MediaClass.CHANNEL,
        MediaType.MUSIC,
    ),
    (
        "playlists",
        "Playlists",
        MediaClass.DIRECTORY,
        MediaType.PLAYLIST,
        MediaClass.PLAYLIST,
        MediaType.PLAYLIST,
    ),
)

_ROOT_SECTIONS: tuple[_BrowseSection, ...] = (
    (
        "super_media_hub",
        "Super-Media-Hub",
        MediaClass.DIRECTORY,
        MediaType.VIDEO,
        _HUB_CHILDREN,
    ),
    (
        "music_companion",
        "Music Companion",
        MediaClass.DIRECTORY,
        MediaType.MUSIC,
        _MUSIC_CHILDREN,
    ),
)

_LEAF_CAT_MAP: dict[str, _BrowseCat] = {
    c[0]: c for c in (*_HUB_CHILDREN, *_MUSIC_CHILDREN)
}
_LEAF_CAT_MAP["routines"] = (
    "routines",
    "Routines",
    MediaClass.DIRECTORY,
    MediaType.PLAYLIST,
    MediaClass.APP,
    MediaType.PLAYLIST,
)

_SECTION_MAP: dict[str, _BrowseSection] = {s[0]: s for s in _ROOT_SECTIONS}

_BROWSE_ALIASES: dict[str, str] = {
    "media_hub": "super_media_hub",
    "super-media-hub": "super_media_hub",
    "music-companion": "music_companion",
    "music": "library",
    "video": "youtube",
    "youtube_video": "youtube",
    "cinema_continue_watching": "continue_watching",
    "tv": "live_tv",
}

_KNOWN_KEYS: frozenset[str] = frozenset(
    {*_SECTION_MAP, *_LEAF_CAT_MAP, *_BROWSE_ALIASES}
)


def _safe_media_class(raw: Any, fallback: MediaClass) -> MediaClass | str:
    if isinstance(raw, MediaClass):
        return raw
    if isinstance(raw, str) and raw.strip():
        val = raw.strip().lower()
        for member in MediaClass:
            if member.value == val:
                return member
        return val
    return fallback


def _safe_media_type(raw: Any, fallback: MediaType) -> MediaType | str:
    if isinstance(raw, MediaType):
        return raw
    if isinstance(raw, str) and raw.strip():
        val = raw.strip().lower()
        for member in MediaType:
            if member.value == val:
                return member
        return val
    return fallback


def _item_to_browse_media(
    item: dict[str, Any],
    default_class: MediaClass,
    default_type: MediaType,
) -> BrowseMedia | None:
    content_id = str(
        item.get("media_content_id")
        or item.get("media_id")
        or item.get("uri")
        or item.get("id")
        or ""
    ).strip()
    if not content_id:
        return None
    title = str(item.get("title") or item.get("name") or content_id).strip()
    thumb = item.get("thumbnail") or item.get("artwork_url") or item.get("image")
    return BrowseMedia(
        media_class=_safe_media_class(item.get("media_class"), default_class),
        media_content_id=content_id,
        media_content_type=_safe_media_type(
            item.get("media_content_type") or item.get("type"), default_type
        ),
        title=title,
        can_play=bool(item.get("can_play", True)),
        can_expand=bool(item.get("can_expand", False)),
        thumbnail=str(thumb).strip() if thumb else None,
    )


def _library_items(
    library: dict[str, list[dict[str, Any]]], canonical_key: str
) -> list[dict[str, Any]]:
    keys = [canonical_key] + [
        alias for alias, target in _BROWSE_ALIASES.items() if target == canonical_key
    ]
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for key in keys:
        for raw in library.get(key, ()):
            raw_id = str(
                raw.get("media_content_id")
                or raw.get("media_id")
                or raw.get("uri")
                or raw.get("id")
                or ""
            ).strip()
            if raw_id and raw_id not in seen:
                seen.add(raw_id)
                items.append(raw)
    return items


def _hub_bridge_nodes(canonical: str) -> list[BrowseMedia]:
    if canonical == "library":
        return [
            BrowseMedia(
                media_class=MediaClass.MUSIC,
                media_content_id=f"media-source://{DOMAIN}/live_stream",
                media_content_type=MediaType.MUSIC,
                title="Live Hub Audio Stream",
                can_play=True,
                can_expand=False,
            )
        ]
    if canonical == "playlists":
        return [
            BrowseMedia(
                media_class=MediaClass.DIRECTORY,
                media_content_id=f"media-source://{DOMAIN}/playlists",
                media_content_type=MediaType.PLAYLIST,
                title="Media Hub Playlists",
                can_play=False,
                can_expand=True,
            )
        ]
    if canonical == "liked":
        return [
            BrowseMedia(
                media_class=MediaClass.DIRECTORY,
                media_content_id=f"media-source://{DOMAIN}/liked",
                media_content_type=MediaType.MUSIC,
                title="Media Hub Liked Tracks",
                can_play=False,
                can_expand=True,
            )
        ]
    return []


def build_browse_media_tree(
    *,
    device_name: str,
    library: dict[str, list[dict[str, Any]]],
    has_media_hub: bool,
    media_content_type: MediaType | str | None,
    media_content_id: str | None,
) -> BrowseMedia:
    """Build the launcher BrowseMedia hierarchy (Super-Media-Hub & Music Companion)."""
    raw_id = (media_content_id or "").strip()
    if not raw_id or raw_id == "root":
        children: list[BrowseMedia] = [
            BrowseMedia(
                media_class=sec_class,
                media_content_id=sec_id,
                media_content_type=sec_type,
                title=sec_title,
                can_play=False,
                can_expand=True,
            )
            for sec_id, sec_title, sec_class, sec_type, _ in _ROOT_SECTIONS
        ]
        if library.get("routines"):
            children.append(
                BrowseMedia(
                    media_class=MediaClass.DIRECTORY,
                    media_content_id="routines",
                    media_content_type=MediaType.PLAYLIST,
                    title="Routines",
                    can_play=False,
                    can_expand=True,
                )
            )
        for extra_key, extra_items in library.items():
            if extra_key not in _KNOWN_KEYS and extra_items:
                children.append(
                    BrowseMedia(
                        media_class=MediaClass.DIRECTORY,
                        media_content_id=extra_key,
                        media_content_type=MediaType.PLAYLIST,
                        title=extra_key.replace("_", " ").title(),
                        can_play=False,
                        can_expand=True,
                    )
                )
        return BrowseMedia(
            media_class=MediaClass.DIRECTORY,
            media_content_id="root",
            media_content_type=MediaType.APPS,
            title=device_name or "Smart Home Launcher",
            can_play=False,
            can_expand=True,
            children_media_class=MediaClass.DIRECTORY,
            children=children,
        )

    norm_key = raw_id.lower()
    canonical = _BROWSE_ALIASES.get(norm_key, norm_key)

    if canonical in _SECTION_MAP:
        sec_id, sec_title, sec_class, sec_type, subcats = _SECTION_MAP[canonical]
        sec_children: list[BrowseMedia] = [
            BrowseMedia(
                media_class=cat_class,
                media_content_id=cat_id,
                media_content_type=cat_type,
                title=cat_title,
                can_play=False,
                can_expand=True,
            )
            for cat_id, cat_title, cat_class, cat_type, _, _ in subcats
        ]
        for raw_item in _library_items(library, canonical):
            node = _item_to_browse_media(raw_item, MediaClass.PLAYLIST, sec_type)
            if node is not None:
                sec_children.append(node)
        return BrowseMedia(
            media_class=sec_class,
            media_content_id=sec_id,
            media_content_type=sec_type,
            title=sec_title,
            can_play=False,
            can_expand=True,
            children_media_class=MediaClass.DIRECTORY,
            children=sec_children,
        )

    cat_meta = _LEAF_CAT_MAP.get(canonical)
    raw_items = _library_items(library, canonical)
    if cat_meta is None and not raw_items:
        raise BrowseError(f"Media not found: {media_content_type}/{raw_id}")

    if cat_meta is not None:
        _, cat_title, cat_class, cat_type, item_class, item_type = cat_meta
    else:
        cat_title = canonical.replace("_", " ").title()
        cat_class = MediaClass.DIRECTORY
        cat_type = MediaType.PLAYLIST
        item_class = MediaClass.TRACK
        item_type = MediaType.MUSIC

    parsed_children: list[BrowseMedia] = []
    for raw_item in raw_items:
        node = _item_to_browse_media(raw_item, item_class, item_type)
        if node is not None:
            parsed_children.append(node)
    if has_media_hub and not parsed_children:
        parsed_children = _hub_bridge_nodes(canonical)

    return BrowseMedia(
        media_class=cat_class,
        media_content_id=canonical,
        media_content_type=cat_type,
        title=cat_title,
        can_play=False,
        can_expand=True,
        children_media_class=item_class,
        children=parsed_children,
    )
