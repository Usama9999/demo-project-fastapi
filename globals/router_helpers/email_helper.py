from __future__ import print_function
import os
from fastapi import HTTPException
import requests
from globals.rest_helper.status import STATUS_CODE

brevoKey = ""


async def sendResetEmail(email: str, full_name: str, otp: int):
    try:
        headers = {}
        headers["accept"] = "application/json"
        headers["api-key"] = brevoKey
        headers["content-type"] = "application/json"
        data = {
            "sender": {"name": "Dubbler", "email": "sandro.rizzo007@hotmail.com"},
            "to": [
                {
                    "email": email,
                }
            ],
            "htmlContent": f"<!DOCTYPE html> <html> <body> <h1>Reset Password</h1><h3>Hi, {full_name}</h3> <p>We have received your request to reset your password.\n Your OTP : {otp}</p> <p>\n\nTeam Dubbler</p> </body> </html>",
            "textContent": "Reset password",
            "subject": "Reset password",
        }
        res = make_request(
            url="https://api.brevo.com/v3/smtp/email", headers=headers, data=data
        )
        print(res.status_code)
        print(res.text)
        return res
    except:
        raise HTTPException(
            status_code=STATUS_CODE.SERVER_ERROR, detail="Otp could not be sent"
        )


async def sendEmail(email: str, first_name: str, last_name: str, otp: int):
    try:

        headers = {}
        headers["accept"] = "application/json"
        headers["api-key"] = brevoKey
        headers["content-type"] = "application/json"
        data = {
            "sender": {"name": "Dubbler", "email": "sandro.rizzo007@hotmail.com"},
            "to": [
                {
                    "email": email,
                }
            ],
            "htmlContent": f"<!DOCTYPE html> <html> <body> <h1>Confirm you email</h1> <p>Please confirm your email address by entering this OTP: {otp}</p> </body> </html>",
            "textContent": "Please confirm your email address",
            "subject": "Email Verification",
        }
        make_request(
            url="https://api.brevo.com/v3/smtp/email", headers=headers, data=data
        )
    except:
        raise HTTPException(
            status_code=STATUS_CODE.SERVER_ERROR, detail="Otp could not be sent"
        )


def make_request(url, data=None, headers=None):
    try:
        if data:
            response = requests.post(url, headers=headers, json=data)
        return response
    except Exception as error:
        raise HTTPException(
            status_code=STATUS_CODE.SERVER_ERROR, detail="request error"
        )
