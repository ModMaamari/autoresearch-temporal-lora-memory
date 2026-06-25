from memory_system.scrub import scrub_text


def test_scrubs_common_secrets():
    text = "api_key=supersecret password: hunter2 ghp_abcdefghijklmnopqrstuvwxyz"
    scrubbed = scrub_text(text)
    assert "supersecret" not in scrubbed
    assert "hunter2" not in scrubbed
    assert "ghp_" not in scrubbed
