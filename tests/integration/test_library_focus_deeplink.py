"""Integration tests for Library deep-link focus and absolute job filepaths."""

from __future__ import annotations

from pathlib import Path

import httpx

from app.config import AppConstants, Settings
from app.db.repositories import MediaFileUpsert, utc_now_iso


def _upsert_movie(api_app, storage_dir: Path, rel_path: str, *, size_bytes: int = 100) -> int:
    abs_path = storage_dir / rel_path
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    abs_path.write_bytes(b"media")
    folder = "/" + rel_path.rsplit("/", 1)[0]
    return api_app.state.media_repo.upsert(
        MediaFileUpsert(
            filepath=rel_path,
            folder=folder,
            filename=rel_path.rsplit("/", 1)[-1],
            size_bytes=size_bytes,
            mtime=1_700_000_000.0,
            duration_us=1_000_000,
            resolution="1080p",
            video_codec="HEVC",
            audio_summary_json="[]",
            subtitle_count=0,
            container_title="",
            has_global_tags=False,
            has_aac_51=False,
            has_ac3_eac3=False,
            raw_json="{}",
            scanned_at=utc_now_iso(),
        )
    )


def _job_payload(*, filepath: str) -> dict:
    return {
        "filepath": filepath,
        "config": {
            "container": {"title": "", "strip_global_tags": True},
            "audio_conversion": {"enabled": False},
            "tracks": [
                {"id": 0, "type": "video", "enabled": True, "default_track": True},
                {"id": 1, "type": "audio", "enabled": True, "default_track": True},
            ],
            "output_mode": "replace",
        },
    }


class TestLibraryFocusDeepLink:
    async def test_files_focus_resolves_page_and_index_for_large_folder(
        self,
        api_client: httpx.AsyncClient,
        api_app,
        test_settings: Settings,
    ) -> None:
        names = ["Alpha", "Bravo", "Charlie", "Delta", "Echo"]
        ids = {
            name: _upsert_movie(
                api_app, test_settings.storage_dir, f"movies/{name}.mkv"
            )
            for name in names
        }

        resp = await api_client.get(
            "/api/files",
            params={
                "folder": "/movies",
                "sort": "filename",
                "order": "asc",
                "limit": 2,
                "page": 1,
                "focus_filepath": "movies/Charlie.mkv",
            },
        )
        assert resp.status_code == AppConstants.HTTP_OK
        data = resp.json()
        assert data["page"] == 2
        assert data["total_pages"] == 3
        assert data["focus_file_id"] == ids["Charlie"]
        assert data["focus_index"] == 2
        assert [item["filename"] for item in data["items"]] == [
            "Charlie.mkv",
            "Delta.mkv",
        ]

    async def test_files_focus_accepts_absolute_storage_path(
        self,
        api_client: httpx.AsyncClient,
        api_app,
        test_settings: Settings,
    ) -> None:
        ids = {
            name: _upsert_movie(
                api_app, test_settings.storage_dir, f"movies/{name}.mkv"
            )
            for name in ["Alpha", "Bravo", "Charlie"]
        }
        absolute_path = str(test_settings.storage_dir / "movies" / "Charlie.mkv")

        resp = await api_client.get(
            "/api/files",
            params={
                "folder": "/movies",
                "limit": 2,
                "focus_filepath": absolute_path,
            },
        )

        assert resp.status_code == AppConstants.HTTP_OK
        data = resp.json()
        assert data["page"] == 2
        assert data["focus_file_id"] == ids["Charlie"]
        assert data["focus_index"] == 2
        assert [item["filename"] for item in data["items"]] == [
            "Charlie.mkv",
        ]

    async def test_files_focus_unknown_file_returns_first_page_without_anchor(
        self,
        api_client: httpx.AsyncClient,
        api_app,
        test_settings: Settings,
    ) -> None:
        for name in ["Alpha", "Bravo", "Charlie"]:
            _upsert_movie(
                api_app, test_settings.storage_dir, f"movies/{name}.mkv"
            )

        resp = await api_client.get(
            "/api/files",
            params={
                "folder": "/movies",
                "limit": 2,
                "focus_filepath": "movies/Missing.mkv",
            },
        )

        assert resp.status_code == AppConstants.HTTP_OK
        data = resp.json()
        assert data["page"] == 1
        assert data["focus_file_id"] is None
        assert data["focus_index"] is None
        assert [item["filename"] for item in data["items"]] == [
            "Alpha.mkv",
            "Bravo.mkv",
        ]


class TestAbsoluteJobPathNavigation:
    async def test_create_job_with_absolute_storage_filepath_normalizes_to_relative(
        self,
        api_client: httpx.AsyncClient,
        api_app,
        test_settings: Settings,
    ) -> None:
        _upsert_movie(api_app, test_settings.storage_dir, "movies/Dune.mkv")
        absolute_path = str(test_settings.storage_dir / "movies" / "Dune.mkv")

        resp = await api_client.post(
            "/api/jobs", json=_job_payload(filepath=absolute_path)
        )

        assert resp.status_code == AppConstants.HTTP_ACCEPTED
        created = resp.json()
        assert created["filepath"] == "movies/Dune.mkv"

        list_resp = await api_client.get("/api/jobs")
        assert list_resp.status_code == AppConstants.HTTP_OK
        listed = list_resp.json()
        assert listed["queued"][0]["filepath"] == "movies/Dune.mkv"

        cancel = await api_client.delete(f"/api/jobs/{created['id']}")
        assert cancel.status_code == AppConstants.HTTP_OK
