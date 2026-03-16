from __future__ import annotations

import os
from typing import Any, Optional
from urllib.parse import quote

import requests
import streamlit as st

from frontend.dashboard import (
    render_admin,
    render_analytics,
    render_favorites,
    render_home,
    render_search,
)

API_BASE_URL = os.getenv("WEATHERSCOPE_API_BASE", "http://localhost:8003")


class ApiClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.strip().rstrip("/")
        self.token: Optional[str] = None

    def set_token(self, token: Optional[str]) -> None:
        self.token = token

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        clean_path = quote(path.strip(), safe="/?=&%")
        url = f"{self.base_url}{clean_path}"
        headers = kwargs.pop("headers", {})
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        try:
            response = requests.request(method, url, headers=headers, timeout=15, **kwargs)
        except requests.RequestException as exc:
            return {"ok": False, "error": str(exc)}

        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", response.text)
            except ValueError:
                detail = response.text
            return {"ok": False, "error": f"{response.status_code}: {detail}"}
        if response.content:
            return {"ok": True, "data": response.json()}
        return {"ok": True, "data": {}}

    def get(self, path: str, **kwargs: Any) -> dict[str, Any]:
        return self._request("GET", path, **kwargs)

    def post(self, path: str, **kwargs: Any) -> dict[str, Any]:
        return self._request("POST", path, **kwargs)

    def delete(self, path: str, **kwargs: Any) -> dict[str, Any]:
        return self._request("DELETE", path, **kwargs)


st.set_page_config(page_title="WeatherScope", layout="wide")

if "token" not in st.session_state:
    st.session_state.token = None
if "username" not in st.session_state:
    st.session_state.username = None

api_client = ApiClient(API_BASE_URL)
api_client.set_token(st.session_state.token)

with st.sidebar:
    st.subheader("Account")
    if st.session_state.token:
        st.success(f"Logged in as {st.session_state.username}")
        if st.button("Logout"):
            api_client.post("/auth/logout")
            st.session_state.token = None
            st.session_state.username = None
            api_client.set_token(None)
    else:
        with st.form("login_form"):
            login_user = st.text_input("Username")
            login_pass = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login")
        if submitted:
            result = api_client.post("/auth/login", json={"username": login_user, "password": login_pass})
            if result["ok"]:
                st.session_state.token = result["data"]["access_token"]
                st.session_state.username = login_user
                api_client.set_token(st.session_state.token)
                st.success("Login successful")
            else:
                st.error(result["error"])

        with st.expander("Register"):
            with st.form("register_form"):
                reg_user = st.text_input("New Username")
                reg_email = st.text_input("Email")
                reg_pass = st.text_input("New Password", type="password")
                reg_submit = st.form_submit_button("Create Account")
            if reg_submit:
                result = api_client.post(
                    "/auth/register",
                    json={"username": reg_user, "email": reg_email, "password": reg_pass},
                )
                if result["ok"]:
                    st.success("Account created. You can log in now.")
                else:
                    st.error(result["error"])

    st.divider()
    page = st.radio(
        "Navigation",
        ["Home", "Search Weather", "Favorites", "Weather Analytics", "Admin Panel"],
    )

if page == "Home":
    render_home(api_client)
elif page == "Search Weather":
    render_search(api_client)
elif page == "Favorites":
    render_favorites(api_client)
elif page == "Weather Analytics":
    render_analytics(api_client)
else:
    render_admin(api_client)
