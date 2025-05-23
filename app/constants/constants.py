SLACK_CHANNEL_NEW_ENTRIES = "#portal-new-carriers-wholesalers"

SLACK_MESSAGES = {
    "carrier": "Test - A new carrier has been added. Pending of Approval. - {name}",
    "wholesaler": "Test - A new wholesaler/GA has been added. Pending of Approval - {name}"
}

EMAIL_PAVO = "hello@pavoinsure.com"
EMAIL_PAVO_SUBJECT = "New carrier or wholesaler has been added"

EMAIL_MESSAGES = {
    "carrier": (
        "<html>"
        "<head>"
        "<style>"
        ".signature-logo {{ max-width: 113.25px; }}"    
        ".signature-img {{ display: block; height: auto; border: 0; width: 100%; }}"
        "</style>"
        "</head>"
        "<body>"
        "<p>Hi Pavo Team,</p>"
        "<p>A new carrier has been added and is waiting for your approval - <strong>{name}</strong>.</p>"
        "<p>Please review this new carrier through Pavo’s Admin Portal.</p>"
        "<p>Sincerely,<br></p>"
        "<img src='https://pavoinsure.com/logo.png' alt='Pavo Logo' width='150' />"
        "<div class='signature-logo'><img src='https://prod-pavo-email-assets-bucket.s3.amazonaws.com/pavo_logo_full_drop_shadow.png' class='signature-img' width='113.25'/></div>"
        "</body></html>"
    ),
    "wholesaler": (
        "<html><body>"
        "<p>Hi Pavo Team,</p>"
        "<p>A new wholesaler/GA has been added and is waiting for your approval - <strong>{name}</strong>.</p>"
        "<p>Please review this new wholesaler/GA through Pavo’s Admin Portal.</p>"
        "<p>Sincerely,<br>"
        "<img src='https://pavoinsure.com/logo.png' alt='Pavo Logo' width='150' /></p>"
        "</body>"
        "</html>"
    ),
}    