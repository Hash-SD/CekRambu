"""Streamlit entry point for Rambu Nusantara."""

import importlib
import app.main as _app_main

importlib.reload(_app_main)
main = _app_main.main


if __name__ == "__main__":
    main()

