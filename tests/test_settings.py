from config.settings import get_allowed_hosts


def test_allowed_hosts_include_exact_vercel_deployment_hostname():
    assert get_allowed_hosts(
        "localhost,api.example.com",
        "meid-preview-123.vercel.app",
    ) == ["localhost", "api.example.com", "meid-preview-123.vercel.app"]


def test_allowed_hosts_do_not_duplicate_vercel_hostname():
    assert get_allowed_hosts(
        "localhost,meid-preview-123.vercel.app",
        "meid-preview-123.vercel.app",
    ) == ["localhost", "meid-preview-123.vercel.app"]


def test_allowed_hosts_ignore_empty_vercel_hostname():
    assert get_allowed_hosts("localhost,127.0.0.1", "") == [
        "localhost",
        "127.0.0.1",
    ]
