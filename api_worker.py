# api_worker.py
"""
Background worker threads for performing asynchronous GET requests against the
IDO Cloud facestore/face API endpoints (marketplace search + single-dial detail
resolution). Kept off the GUI thread via QThread so the UI stays responsive.
"""

import requests
from PyQt6.QtCore import QThread, pyqtSignal
from config import APP_KEY, DIAL_API_URL, DETAIL_API_URL, STATIC_PAYLOAD


class DialSearchWorker(QThread):
    """Queries the marketplace listing endpoint for dials matching a model/keyword."""

    search_completed = pyqtSignal(list, str)
    search_failed = pyqtSignal(str)

    def __init__(self, model, keyword, auth_token, hw_config):
        super().__init__()
        self.model = model
        self.keyword = keyword
        self.auth_token = auth_token
        self.hw_config = hw_config

    def run(self):
        headers = {
            "Authorization": self.auth_token,
            "appKey": APP_KEY,
            "Content-Type": "application/json",
        }

        # Clone the base payload template, then merge the GUI-provided hardware
        # environment config (deviceId / otaVersion / appFaceVersion / etc.) on top.
        params = STATIC_PAYLOAD.copy()
        if self.hw_config and isinstance(self.hw_config, dict):
            params.update(self.hw_config)

        # Inject filter hooks.
        if self.model:
            params["model"] = self.model
        if self.keyword:
            params["keyword"] = self.keyword

        try:
            response = requests.get(
                DIAL_API_URL,
                headers=headers,
                params=params,
                timeout=12,
            )
            raw_text = response.text

            if response.status_code != 200:
                self.search_failed.emit(
                    f"Server returned status code: {response.status_code}\n\nResponse:\n{raw_text}"
                )
                return

            try:
                data = response.json()

                if isinstance(data, dict) and data.get("status") == 201000:
                    self.search_failed.emit(f"Session Token invalid: {data.get('message')}")
                    return

                dial_list = []
                if isinstance(data, dict):
                    result = data.get("result")

                    if isinstance(result, list):
                        looks_like_categories = bool(result) and isinstance(result[0], dict) and (
                            "faceList" in result[0] or
                            ("items" in result[0] and "faceList" not in result[0] and "otaFaceName" not in result[0])
                        )

                        if looks_like_categories:
                            # Scenario A: nested category breakdown, e.g.
                            # result -> category -> faceList (V4 marketplace layout).
                            # NOTE: category objects also carry their own "id" field
                            # (e.g. id: -2), so that key alone can't distinguish a
                            # category from a dial - the presence of "faceList" is
                            # the reliable signal that this entry is a category.
                            for category in result:
                                if isinstance(category, dict):
                                    faces = category.get("faceList") or category.get("items") or []
                                    for face in faces:
                                        if isinstance(face, dict):
                                            face["_category"] = category.get("name", "General")
                                            dial_list.append(face)
                        else:
                            # Scenario B: flat list of dial items.
                            for face in result:
                                if isinstance(face, dict):
                                    face["_category"] = "General"
                                    dial_list.append(face)

                    elif isinstance(result, dict):
                        # Scenario C: result wraps a paginated metadata object.
                        items = result.get("items") or result.get("list") or result.get("data") or []
                        for face in items:
                            if isinstance(face, dict):
                                face["_category"] = "General"
                                dial_list.append(face)

                    if not dial_list:
                        # Scenario D: fallback - root-level container keys.
                        root_items = data.get("data") or data.get("items") or data.get("list") or []
                        if isinstance(root_items, list):
                            for face in root_items:
                                if isinstance(face, dict):
                                    face["_category"] = "General"
                                    dial_list.append(face)

                self.search_completed.emit(dial_list, raw_text)
            except Exception as parse_err:
                self.search_completed.emit([], f"JSON Parse Error: {str(parse_err)}\n\nRaw Response:\n{raw_text}")
        except Exception as e:
            self.search_failed.emit(str(e))


class DialDetailWorker(QThread):
    """Resolves a single dial id to its full detail payload (including download URL)."""

    detail_completed = pyqtSignal(dict)
    detail_failed = pyqtSignal(str)

    def __init__(self, dial_id, auth_token, hw_config=None):
        super().__init__()
        self.dial_id = dial_id
        self.auth_token = auth_token
        self.hw_config = hw_config

    def run(self):
        if not self.dial_id or str(self.dial_id).strip() in ("", "0"):
            self.detail_failed.emit(f"Invalid dial id: {self.dial_id!r}")
            return

        headers = {
            "Authorization": self.auth_token,
            "appKey": APP_KEY,
        }

        # Merge the base payload template with the GUI-provided hardware
        # environment config so the detail lookup mirrors the search request.
        params = STATIC_PAYLOAD.copy()
        if self.hw_config and isinstance(self.hw_config, dict):
            params.update(self.hw_config)

        params.update({
            "id": int(self.dial_id) if str(self.dial_id).isdigit() else self.dial_id,
            "language": "en",
        })

        try:
            response = requests.get(
                DETAIL_API_URL,
                headers=headers,
                params=params,
                timeout=10,
            )

            if response.status_code != 200:
                self.detail_failed.emit(f"Detail error status: {response.status_code}\n{response.text}")
                return

            data = response.json()

            if data.get("status") not in (0, 200, None):
                self.detail_failed.emit(f"{data.get('status')}: {data.get('message')}")
                return

            result_obj = data.get("result") or {}
            self.detail_completed.emit(result_obj)
        except Exception as e:
            self.detail_failed.emit(str(e))