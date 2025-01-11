import os
import base64
import smtplib
from django.conf import settings
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

# import celery task
from celery import shared_task

class SendOtp:
    
    # send otp for forgot password
    @shared_task
    def send_otp(otp, email, smtp_server, smtp_port, smtp_username, sender_email, smtp_password):
        
        html_content=""
        html_content+=f"""
        <div style="font-family: Helvetica, Arial, sans-serif; min-width: 1000px; overflow: auto; line-height: 2;">
            <div style="margin: 50px auto; width: 100%; padding: 20px 0;">
                <p style="font-size: 16px;">Hi,</p>
                <p style="font-size: 14px;">Please enter the above numerical code on the Access Guardian website or app to proceed with the password reset. Please note that this OTP is valid for a short period, usually around 5 minutes.</p>
                <h2 style="margin: 0 auto; width: max-content; padding: 0 10px; color: #00466a; border: 2px solid #00466a; border-radius: 4px; text-align: center;">{otp}</h2>
                <p style="font-size: 16px;">
                    Thanks,<br />
                    Access Guardian
                </p>
                <hr style="border: none; border-top: 1px solid #eee;" />
            </div>
        </div>
        """
        
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = email
        msg['Subject'] = 'Access Guardian - Forgot Password'
        
        html_part = MIMEText(html_content, 'html')
        msg.attach(html_part)
        
        # Connect to the SMTP server and send the email
        try:
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            server.login(smtp_username, smtp_password)
            server.sendmail(smtp_username, email, msg.as_string())
            server.quit()
            
            success_message = f"OTP send {email} successfully."
            response_data = {'result': 'success', 'message': success_message}

        except smtplib.SMTPConnectError as e:
            error_message = f"SMTP connection error: {str(e)}"
            response_data = {'result': 'error', 'message': error_message}

        except smtplib.SMTPAuthenticationError:
            error_message = "Error: Authentication failed. Check your SMTP username and password."
            response_data = {'result': 'error', 'message': error_message}

        except smtplib.SMTPException as e:
            error_message = f"Error sending email: {str(e)}"
            response_data = {'result': 'error', 'message': error_message}

        except Exception as e:
            
            error_message = f"An unexpected error occurred: {str(e)}"
            response_data = {'result': 'error', 'message': error_message}

        return response_data
    
    # send otp for email verify
    @shared_task
    def send_email_verify_otp(otp, email, smtp_server, smtp_port, smtp_username, sender_email, smtp_password):
        
        html_content=""
        html_content+=f"""
        <div style="font-family: Helvetica, Arial, sans-serif; min-width: 1000px; overflow: auto; line-height: 2;">
            <div style="margin: 50px auto; width: 100%; padding: 20px 0;">
                <p style="font-size: 16px;">Hi,</p>
                <p style="font-size: 14px;">The email contains a One-Time Password (OTP) that you need to enter on the Access Guardian website or app to complete the email verification process. This OTP is typically a numerical code that is valid for a short period, usually around 15 minutes.</p>
                <h2 style="margin: 0 auto; width: max-content; padding: 0 10px; color: #00466a; border: 2px solid #00466a; border-radius: 4px; text-align: center;">{otp}</h2>
                <p style="font-size: 16px;">
                    Thanks,<br />
                    Access Guardian Team
                </p>
                <hr style="border: none; border-top: 1px solid #eee;" />
            </div>
        </div>
        """
        
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = email
        msg['Subject'] = 'Access Guardian - Email Verification'
        
        html_part = MIMEText(html_content, 'html')
        msg.attach(html_part)
        
        # Connect to the SMTP server and send the email
        try:
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            server.login(smtp_username, smtp_password)
            server.sendmail(smtp_username, email, msg.as_string())
            server.quit()
            
            success_message = f"OTP send {email} successfully."
            response_data = {'result': 'success', 'message': success_message}

        except smtplib.SMTPConnectError as e:
            error_message = f"SMTP connection error: {str(e)}"
            response_data = {'result': 'error', 'message': error_message}

        except smtplib.SMTPAuthenticationError:
            error_message = "Error: Authentication failed. Check your SMTP username and password."
            response_data = {'result': 'error', 'message': error_message}

        except smtplib.SMTPException as e:
            error_message = f"Error sending email: {str(e)}"
            response_data = {'result': 'error', 'message': error_message}

        except Exception as e:
            
            error_message = f"An unexpected error occurred: {str(e)}"
            response_data = {'result': 'error', 'message': error_message}

        return response_data
        
        
       