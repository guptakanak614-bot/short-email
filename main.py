import streamlit as st
import imaplib
import email
from email.header import decode_header
from transformers import pipeline

st.title("📩 Email Summarizer by Date")

# User Inputs
EMAIL = st.text_input("Enter Gmail Address")
PASSWORD = st.text_input("Enter Gmail App Password", type="password")

selected_date = st.date_input("Select a date")

# Load summarizer model
@st.cache_resource
def load_model():
    return pipeline("summarization", model="facebook/bart-large-cnn")

summarizer = load_model()

# Fetch Emails
def fetch_emails(email_id, password, target_date):
    mail = imaplib.IMAP4_SSL("imap.gmail.com")
    mail.login(email_id, password)
    mail.select("inbox")

    status, messages = mail.search(None, "ALL")
    email_ids = messages[0].split()[-50:]

    result = []

    for num in email_ids:
        status, msg_data = mail.fetch(num, "(RFC822)")
        raw_email = msg_data[0][1]
        msg = email.message_from_bytes(raw_email)

        try:
            parsed_date = email.utils.parsedate_to_datetime(msg["date"])
            formatted_date = parsed_date.strftime("%Y-%m-%d")
        except:
            continue

        if formatted_date != str(target_date):
            continue

        subject = msg["subject"]
        sender = msg["from"]

        body = ""

        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    try:
                        body += part.get_payload(decode=True).decode()
                    except:
                        pass
        else:
            try:
                body = msg.get_payload(decode=True).decode()
            except:
                pass

        result.append({
            "subject": subject,
            "from": sender,
            "body": body
        })

    mail.logout()
    return result


if st.button("Summarize Emails"):

    if not EMAIL or not PASSWORD:
        st.error("Please enter Email and App Password")
    else:
        try:
            emails = fetch_emails(EMAIL, PASSWORD, selected_date)

            if emails:
                st.success(f"Found {len(emails)} emails")

                for i, mail_data in enumerate(emails, 1):

                    st.subheader(f"{i}. {mail_data['subject']}")
                    st.write(f"📧 From: {mail_data['from']}")

                    body = mail_data["body"][:2000]

                    if len(body.strip()) > 50:
                        summary = summarizer(
                            body,
                            max_length=80,
                            min_length=20,
                            do_sample=False
                        )

                        st.write("### Summary")
                        st.write(summary[0]["summary_text"])
                    else:
                        st.write("Email content too short for summarization.")

                    st.write("---")

            else:
                st.warning("No emails found for this date")

        except Exception as e:
            st.error(f"Error: {e}")