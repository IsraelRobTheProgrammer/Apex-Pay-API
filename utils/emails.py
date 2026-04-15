import logging

logger = logging.getLogger(__name__)


class EmailUtil:
    @staticmethod
    def send_verification_email(email: str, token: str):
        # In prod, use SendGrid, Mailgun, or AWS SES
        with open("log.txt", mode="w") as email_file:
            content = f"Sending email to {email}: Verification Link: https://apexpay.com/verify?token={token}"
            email_file.write(content)
        logger.error(
            f"Sending email to {email}: Verification Link: https://apexpay.com/verify?token={token}"
        )
