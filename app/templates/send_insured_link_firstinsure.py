firstinsure_email_body = """
<!DOCTYPE html>
<html lang="en" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:v="urn:schemas-microsoft-com:vml">
<head>
<title></title>
<meta content="text/html; charset=utf-8" http-equiv="Content-Type"/>
<meta content="width=device-width, initial-scale=1.0" name="viewport"/>
<style>
		* {{
			box-sizing: border-box;
		}}
		body {{
			margin: 0;
			padding: 0;
		}}
		a[x-apple-data-detectors] {{
			color: inherit !important;
			text-decoration: inherit !important;
		}}
		#MessageViewBody a {{
			color: inherit;
			text-decoration: none;
		}}
		p {{
			line-height: inherit
		}}
		.desktop_hide,
		.desktop_hide table {{
			mso-hide: all;
			display: none;
			max-height: 0px;
			overflow: hidden;
		}}
		.image_block img+div {{
			display: none;
		}}
		@media (max-width:768px) {{
			.mobile_hide {{
				display: none;
			}}
			.row-content {{
				width: 100% !important;
			}}
			.stack .column {{
				width: 100%;
				display: block;
			}}
			.mobile_hide {{
				min-height: 0;
				max-height: 0;
				max-width: 0;
				overflow: hidden;
				font-size: 0px;
			}}
			.desktop_hide,
			.desktop_hide table {{
				display: table !important;
				max-height: none !important;
			}}
			.row-1 .column-1,
			.row-3 .column-1 {{
				padding: 30px 20px !important;
			}}
		}}
	</style>
</head>
<body style="background-color: #ffffff; margin: 0; padding: 0;">
<table width="100%" border="0" cellpadding="0" cellspacing="0" style="background-color: #ffffff;">
<tr><td>
<!-- Logo Header -->
<table align="center" width="795" cellpadding="0" cellspacing="0" style="background-color: #f3f3f3; margin: 0 auto;">
<tr><td style="padding: 20px;">
	<div align="center">
		<img src="https://prod-pavo-email-assets-bucket.s3.amazonaws.com/pavo_logo_full_green_background.png" width="226.5" style="border-radius: 6px; display: block;" />
	</div>
</td></tr>
</table>

<!-- Body -->
<table align="center" width="795" cellpadding="0" cellspacing="0" style="background-color: #f3f3f3; margin: 0 auto;">
<tr><td style="padding: 20px;">
	<div style="font-family: Arial, sans-serif; font-size: 16px; color: #101112;">
		<p style="margin-bottom: 20px;">Hi {insured_name}:</p>
		<p style="margin-bottom: 20px;">To view your loan details, including the financing terms and conditions, and to submit your monthly payment, please click the button below to access your customer portal.</p>
	</div>

	<!-- Button -->
	<div align="center" style="margin: 20px 0;">
		{account_number_block}
		<a href="https://pbs.first-quotes.com/customerlogin.aspx?portfolio=900" style="background-color:#006269;color:#ffffff;font-family:Arial, sans-serif;font-size:16px;border-radius:4px;padding:10px 20px;text-decoration:none;display:inline-block;">Customer Portal</a>
	</div>

	<div style="font-family: Arial, sans-serif; font-size: 16px; color: #101112;">
		<p style="margin-bottom: 20px;">Please be aware that failure to submit your monthly payment on time may incur in additional fees.</p>
		<p style="margin-bottom: 20px;">If you have any questions, please contact your insurance agent at {agent_email} or <a href="mailto:hello@pavoinsure.com" style="color:#006269; text-decoration: underline;">hello@pavoinsure.com</a>.</p>
		<p>Thank you for your business!</p>
	</div>
</td></tr>
</table>

<!-- Footer Logo -->
<table align="center" width="795" cellpadding="0" cellspacing="0" style="background-color: #f3f3f3; margin: 0 auto;">
<tr><td style="padding: 20px;">
	<div align="left">
		<img src="https://prod-pavo-email-assets-bucket.s3.amazonaws.com/pavo_logo_full_drop_shadow.png" width="113.25" style="display: block;" />
	</div>
</td></tr>
</table>

</td></tr>
</table>
</body>
</html>
"""