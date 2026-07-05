import json
import re
import requests
from pathlib import Path

CONFIG_FILE = Path("sms_config.json")

def load_config():
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass

    return {
        "enabled": False,
        "api_url": "",
        "api_key": "",
        "sender_id": "",
        "route": "otp",
        "method": "post",
        "payload_type": "json",
        "api_key_param": "api_key",
        "mobile_param": "mobile",
        "otp_param": "otp",
        "sender_id_param": "sender_id",
        "route_param": "route"
    }

def load_env_key():
    env_path = Path(".env")
    if env_path.exists():
        try:
            for line in env_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    if k.strip().lower() in ("api_key", "sms_api_key"):
                        v_str = v.strip()
                        if (v_str.startswith('"') and v_str.endswith('"')) or (v_str.startswith("'") and v_str.endswith("'")):
                            v_str = v_str[1:-1]
                        return v_str
        except Exception:
            pass
    return None

class SMSService:
    def __init__(self):
        self.config = load_config()
        if not self.config.get("api_key"):
            env_key = load_env_key()
            if env_key:
                self.config["api_key"] = env_key

    def is_enabled(self):
        return bool(
            self.config.get("enabled") is True
            and self.config.get("api_url")
            and self.config.get("api_key")
        )

    def _clean_mobile(self, mobile):
        mobile = re.sub(r"\D", "", str(mobile or ""))
        if mobile.startswith("+91"):
            mobile = mobile[3:]
        if mobile.startswith("91") and len(mobile) == 12:
            mobile = mobile[2:]
        if mobile.startswith("0") and len(mobile) == 11:
            mobile = mobile[1:]
        return mobile

    def send_otp(self, mobile, otp):
        mobile = self._clean_mobile(mobile)
        if not mobile or len(mobile) != 10:
            return False, "Invalid mobile number."

        if not self.is_enabled():
            return self._send_textbelt_otp(mobile, otp)

        mobile = str(mobile).strip()
        otp = str(otp).strip()
        if not otp.isdigit():
            return False, "Invalid OTP value."
        if len(otp) != 6:
            return False, "OTP must be exactly 6 digits."

        try:
            payload = {
                self.config.get("api_key_param", "api_key"): self.config.get("api_key"),
                self.config.get("mobile_param", "mobile"): mobile,
                self.config.get("otp_param", "otp"): otp,
            }
            if self.config.get("message_param"):
                payload[self.config.get("message_param")] = self.config.get(
                    "message_template",
                    "Your OTP code is {otp}. Do not share this with anyone."
                ).format(otp=otp)
            sender_key = self.config.get("sender_id_param", "sender_id")
            if self.config.get("sender_id"):
                payload[sender_key] = self.config.get("sender_id")
            route_key = self.config.get("route_param", "route")
            if self.config.get("route"):
                payload[route_key] = self.config.get("route")

            api_url = self.config.get("api_url")
            method = str(self.config.get("method", "post") or "post").strip().lower()
            payload_type = str(self.config.get("payload_type", "json") or "json").strip().lower()
            headers = self.config.get("headers") or {}

            if method == "get":
                response = requests.get(api_url, params=payload, headers=headers, timeout=15)
            elif payload_type == "form":
                response = requests.post(api_url, data=payload, headers=headers, timeout=15)
            else:
                response = requests.post(api_url, json=payload, headers=headers, timeout=15)

            if response.status_code in (200, 201):
                return True, "OTP sent successfully."

            return False, f"SMS failed: {response.status_code} - {response.text}"

        except requests.exceptions.RequestException as e:
            return False, f"Network/API error: {e}"

        except Exception as e:
            return False, f"SMS error: {e}"

    def _send_textbelt_otp(self, mobile, otp):
        payload = {
            "phone": mobile,
            "message": self.config.get(
                "message_template",
                "Your OTP code is {otp}. Do not share this with anyone."
            ).format(otp=otp),
            "key": "textbelt"
        }
        try:
            response = requests.post("https://textbelt.com/text", data=payload, timeout=15)
            result = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
            if result.get("success") is True:
                return True, "OTP sent successfully via Textbelt."
            return False, f"Textbelt failed: {result.get('error', response.text)}"
        except requests.exceptions.RequestException as e:
            return False, f"Textbelt network error: {e}"
        except Exception as e:
            return False, f"Textbelt error: {e}"
