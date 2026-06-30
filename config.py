# config.py
"""
Configuration settings, endpoints, and default credentials for the
IDO Cloud Dial Searcher application.
"""

# ---------------------------------------------------------------------------
# Base Endpoints
# ---------------------------------------------------------------------------
MAIN_URL = "https://life-content.idoocloud.com/"
IMAGE_BASE_URL = "https://life-content.idoocloud.com/"

# Marketplace search/listing endpoint (returns category -> faceList groupings)
DIAL_API_URL = "https://device.idoocloud.com/api/device/facestore/get/v4"

# Single-dial detail/lookup endpoint (accepts a dial id + full hardware
# environment payload and returns the resolved download/package metadata)
DETAIL_API_URL = "https://device.idoocloud.com/api/device/face/v4/get"

# ---------------------------------------------------------------------------
# Headers & Credentials
# ---------------------------------------------------------------------------
AUTH_TOKEN = "Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzUxMiJ9.eyJkYXRldGltZSI6MTc4MjQ5ODE4MDE2NywidXNlcl90eXBlIjoiVVNFUiIsInVzZXJfaWQiOiI1NzMwNTEwMzE4NzM3ODU4NTYiLCJzb3VyY2UiOiJhcHAiLCJ0eXBlIjoiYXBwIiwiYXBwX2lkIjoiMTAwMDAiLCJhY2NvdW50IjoiYXJub2xkZnVuZ21hbmNlcGxhdXNrYXNAZ21haWwuY29tIiwiaWF0IjoxNzgyNDk4MTgwLCJleHAiOjQ5MzYwOTgxODB9.dIT3ViKeEMsrZvGEQqF4g11umTECBpPGg-P88bzQh1wAhAkFUSUA0f9RPX4AgycrcRuqTGKTtpB7bB-EdXfoag"
APP_KEY = "800a6444f9c0433c8e88741b6ddf1443"

# ---------------------------------------------------------------------------
# Request Payload Data Template
# ---------------------------------------------------------------------------
STATIC_PAYLOAD = {
    "age": 14,
    "bmi": "19.5",
    "deviceInfoList": [],
    "deviceToken": "c9ZbLleezEwtnKWZ4Qmzwj:APA91bG3U6SBxQz0BJZSANSgaDVUTvbJHJH6LtjwdY17xK3BdtIpJDBJW4ehpivzp6DJ2ruQMw-mVQEG3xi6xFTJMDR2j6eoMR-m8EQ8CH57UMHIDn-ZBS4",
    "height": 168,
    "language": "en",
    "sex": 1,
    "weight": 55
}
