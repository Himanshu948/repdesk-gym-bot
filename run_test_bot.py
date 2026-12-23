"""Enter settings locally. Credentials are kept only in this process."""
import getpass
import os
import secrets
import webhook

if __name__ == "__main__":
    for key, prompt, hidden in [
        ("META_API_VERSION", "Graph API version shown by Meta (vNN.N)", False),
        ("META_PHONE_NUMBER_ID", "Meta test Phone Number ID", False),
        ("META_TEST_RECIPIENT", "Your verified recipient number with country code, digits only", True),
        ("META_ACCESS_TOKEN", "Temporary access token", True),
        ("META_APP_SECRET", "App Secret (not the App ID)", True),
    ]:
        os.environ[key] = (getpass.getpass if hidden else input)(prompt + ": ").strip()
    os.environ["META_VERIFY_TOKEN"] = secrets.token_urlsafe(32)
    print("Copy this verify token into your private Meta webhook settings:")
    print(os.environ["META_VERIFY_TOKEN"])
    webhook.main()
