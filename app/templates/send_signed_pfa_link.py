def generate_signed_pfa_email_body(quote_number, message_body, presigned_url):
    # Define the email body template
    return f"""
    <!DOCTYPE html>
    <html lang="en" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:v="urn:schemas-microsoft-com:vml">
    <head>
        <title>Signed PFA for Quote {quote_number}</title>
        <meta content="text/html; charset=utf-8" http-equiv="Content-Type"/>
        <meta content="width=device-width, initial-scale=1.0" name="viewport"/>
        <style>
            * {{
                box-sizing: border-box;
            }}
            body {{
                margin: 0;
                padding: 0;
                background-color: #ffffff;
                -webkit-text-size-adjust: none;
                text-size-adjust: none;
            }}
            .button {{
                background-color: #006269;
                color: #ffffff !important;  
                padding: 10px 20px;
                text-decoration: none;
                border-radius: 4px;
                display: inline-block;
                margin-top: 20px;
            }}
            table {{
                width: 100%;
                background-color: #f3f3f3;
            }}
            .content-table {{
                margin: 0 auto;
                background-color: #ffffff;
                padding: 20px;
                width: 795px;
            }}
        </style>
    </head>
    <body>
        <table role="presentation">
            <tr>
                <td align="center">
                    <table class="content-table" cellpadding="0" cellspacing="0" role="presentation">
                        <tr>
                            <td>
                                <h2>Hi,</h2>
                                <p>{message_body}</p>
                                <p>Let us know if you have any questions.</p>
                                <div style="text-align: center;">
                                    <a class="button" href="{presigned_url}" target="_blank">Download PFA Signed</a>
                                </div>
                            </td>
                        </tr>
                        <tr>
                            <td>
                                <p>Thank you!</p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """