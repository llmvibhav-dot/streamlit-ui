import streamlit as st
import boto3
import uuid
import time
import requests
import os

from config import *

REGION = os.environ.get("AWS_REGION", "ap-south-1")

s3 = boto3.client("s3", region_name=REGION)
stepfunctions = boto3.client("stepfunctions", region_name=REGION)


if "upload_id" not in st.session_state:
    st.session_state.upload_id = None

if "execution_arn" not in st.session_state:
    st.session_state.execution_arn = None

if "chat_ready" not in st.session_state:
    st.session_state.chat_ready = False


st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Go to",
    [
        "Upload PDF",
        "Processing Status",
        "Chat"
    ]
)


############################################
# Upload Page
############################################

if page == "Upload PDF":

    st.title("Upload PDF")

    files = st.file_uploader(
        "Upload",
        type="pdf",
        accept_multiple_files=True
    )

    if st.button("Upload"):

        if files:

            upload_id = str(uuid.uuid4())

            st.session_state.upload_id = upload_id

            for file in files:

                key = f"{BUCKET_FOLDER}/{upload_id}/{file.name}"

                s3.upload_fileobj(
                    file,
                    BUCKET_NAME,
                    key
                )

            st.success("Upload successful")

            response = stepfunctions.start_execution(
                stateMachineArn=STEP_FUNCTION_ARN,
                input=f'{{"upload_id":"{upload_id}"}}'
            )

            st.session_state.execution_arn = response["executionArn"]

        else:

            st.error("Upload file first")


############################################
# Status Page
############################################

elif page == "Processing Status":

    st.title("Processing")

    if st.session_state.execution_arn:

        status = stepfunctions.describe_execution(
            executionArn=st.session_state.execution_arn
        )["status"]

        st.write(status)

        if status == "SUCCEEDED":

            st.success("Done")

            st.session_state.chat_ready = True

    else:

        st.warning("No execution")


############################################
# Chat Page
############################################

elif page == "Chat":

    st.title("Chat")

    if st.session_state.chat_ready:

        if "messages" not in st.session_state:

            st.session_state.messages = []

        prompt = st.chat_input("Ask")

        if prompt:

            response = requests.post(
                CHAT_API_ENDPOINT,
                json={
                    "question": prompt,
                    "upload_id": st.session_state.upload_id
                }
            )

            answer = response.json()["answer"]

            st.write(answer)

    else:

        st.warning("Wait for processing")