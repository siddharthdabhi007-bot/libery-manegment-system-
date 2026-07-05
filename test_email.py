import smtplib

EMAIL = "siddharthdabhi007@gmail.com"
APP_PASSWORD = "zsmo cdjl eylc oqyx"

server = smtplib.SMTP("smtp.gmail.com", 587)
server.starttls()
server.login(EMAIL, APP_PASSWORD)

print("Login Success")

server.quit()