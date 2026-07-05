# Setup Email OTP Sending

The OTP is currently showing only on the login page (dev mode) because email sending is not configured.

To send OTP directly to members' email addresses, follow these steps:

## Step 1: Enable 2-Step Verification on Gmail

1. Go to https://myaccount.google.com/
2. Click **Security** (left sidebar)
3. Scroll to **2-Step Verification** → Click **Enable**
4. Follow the prompts to add your phone number and verify

## Step 2: Create an App Password

1. After 2-Step Verification is enabled, go back to https://myaccount.google.com/security
2. Scroll to **App passwords** (appears only after 2FA is on)
3. Select **Mail** and **Windows Computer** (or your device)
4. Click **Generate**
5. Gmail will show a **16-character password with spaces** (e.g., `abcd efgh ijkl mnop`)
   - **Copy this password** (including spaces or without spaces, both work)

## Step 3: Update email_config.json

Open `email_config.json` in this project folder and update:

```json
{
  "enabled": true,
  "smtp_server": "smtp.gmail.com",
  "smtp_port": 587,
  "sender_email": "library.system@gmail.com",
  "app_password": "abcd efgh ijkl mnop",
  "sender_name": "Library System"
}
```

Replace:
- `"sender_email"` with the Gmail address you just enabled 2FA on
- `"app_password"` with the 16-character password from Step 2
- Set `"enabled": true`

## Step 4: Test Email Sending

Open PowerShell in the project folder and run:

```powershell
python smtp_test.py your-email@gmail.com
```

If successful, you'll see: `Success: Test email sent.`

## Step 5: Restart the App

Close and restart the Library Management System app. Now:
- Members will receive OTP via their registered email
- OTP will NOT show on the login page anymore (secure)

---

**Troubleshooting:**
- If Step 2 doesn't show "App passwords": 2-Step Verification might not be fully enabled
- If the test fails: double-check the App Password is copied exactly (spaces don't matter)
- Check `email_config.json` is in the project root folder
