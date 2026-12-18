from django.test import Client, override_settings


@override_settings(CORS_ALLOWED_ORIGINS=["https://meid.example"])
def test_api_preflight_allows_only_configured_frontend_origin():
    response = Client().options(
        "/api/v1/sources/",
        HTTP_ORIGIN="https://meid.example",
        HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
    )

    assert response.status_code == 200
    assert response["Access-Control-Allow-Origin"] == "https://meid.example"
    assert "GET" in response["Access-Control-Allow-Methods"]


@override_settings(CORS_ALLOWED_ORIGINS=["https://meid.example"])
def test_api_preflight_rejects_unconfigured_frontend_origin():
    response = Client().options(
        "/api/v1/sources/",
        HTTP_ORIGIN="https://untrusted.example",
        HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
    )

    assert "Access-Control-Allow-Origin" not in response
