# app/components/layout.py
"""Shared layout helpers for Streamlit pages."""

from __future__ import annotations
import streamlit as st


def section(title: str):
    st.markdown(f"## {title}")


def sub(text: str):
    st.markdown(f"**{text}**")


def divider():
    st.markdown("---")
