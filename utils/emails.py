import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import structlog
from api.core.config import settings as st


logger = structlog.get_logger()


class EmailUtil:
    @staticmethod
    def send_verification_email(email: str, token: str):
        try:
            message = MIMEMultipart("alternative")
            message["From"] = st.default_from_email
            message["To"] = email
            message["Subject"] = "Verify Your Account"

            html = f"""\
                        <html> 
                        <body>
                        <h2> Hi there, verify your account using this link
                        Verification Link: https://apexpay.com/verify?token={token}"
                        </h2>
                        </body>
                        </html>
                        """

            part = MIMEText(html, "html")
            message.attach(part)

            with smtplib.SMTP(st.email_host, st.email_host_port) as server:
                server.starttls()
                # server.esmtp_features["auth"] = "LOGIN PLAIN"
                server.login(st.email_host_user, st.email_host_password)

                server.set_debuglevel(1)
                server.send_message(message)

            # In prod, use SendGrid, Mailgun, or AWS SES
            with open("log.txt", mode="w") as email_file:
                content = f"Sending email to {email}: Verification Link: https://apexpay.com/verify?token={token}"
                email_file.write(content)
            logger.info(
                f"Sending email to {email}: Verification Link: https://apexpay.com/verify?token={token}"
            )
        except Exception as e:
            logger.error("something went wrong", reason=e)
