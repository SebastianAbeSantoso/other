
import os
import uuid
import mimetypes
from pathlib import Path
from datetime import datetime, timezone

import boto3
import streamlit as st
from botocore.config import Config
from dotenv import load_dotenv

from database import initialize_database, insert_photo, search_photos, get_categories

load_dotenv()
initialize_database()

st.set_page_config(page_title="Photo Gallery", layout="wide")
st.title("Photo Gallery")


@st.cache_resource
def get_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=os.getenv("S3_ENDPOINT"),
        aws_access_key_id=os.getenv("S3_ACCESS_KEY"),
        aws_secret_access_key=os.getenv("S3_SECRET_KEY"),
        region_name=os.getenv("S3_REGION", "us-east-1"),
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"}
        )
    )


bucket = os.getenv("S3_BUCKET")

if not bucket:
    st.error("S3_BUCKET is missing from .env.")
    st.stop()

s3 = get_s3_client()

upload_tab, gallery_tab = st.tabs(["Upload", "Gallery"])

with upload_tab:
    st.header("Upload Photo")

    uploaded_file = st.file_uploader(
        "Select an image",
        type=["jpg", "jpeg", "png"]
    )

    title = st.text_input("Title")
    description = st.text_area("Description")

    category = st.selectbox(
        "Category",
        ["Nature", "People", "Architecture", "Animals", "Other"]
    )

    tags = st.text_input(
        "Tags",
        help="Separate tags with commas."
    )

    if st.button("Upload Photo"):
        if uploaded_file is None:
            st.error("Please select an image.")

        elif not title.strip():
            st.error("Please enter a title.")

        else:
            image_data = uploaded_file.getvalue()
            extension = Path(uploaded_file.name).suffix.lower()
            object_key = f"photos/{uuid.uuid4().hex}{extension}"

            content_type = (
                uploaded_file.type
                or mimetypes.guess_type(uploaded_file.name)[0]
                or "application/octet-stream"
            )

            timestamp = datetime.now(timezone.utc).isoformat(
                timespec="seconds"
            )

            clean_tags = ", ".join(
                tag.strip()
                for tag in tags.split(",")
                if tag.strip()
            )

            try:
                s3.put_object(
                    Bucket=bucket,
                    Key=object_key,
                    Body=image_data,
                    ContentType=content_type
                )

                try:
                    insert_photo(
                        title=title.strip(),
                        description=description.strip(),
                        tags=clean_tags,
                        category=category,
                        timestamp=timestamp,
                        object_key=object_key,
                        original_filename=uploaded_file.name,
                        content_type=content_type,
                        file_size=len(image_data)
                    )
                except Exception:
                    s3.delete_object(
                        Bucket=bucket,
                        Key=object_key
                    )
                    raise

                st.success("Photo uploaded successfully.")

            except Exception as error:
                st.error(f"Upload failed: {error}")


with gallery_tab:
    st.header("Gallery")

    search_query = st.text_input("Search photos")

    categories = ["All"] + get_categories()
    selected_category = st.selectbox(
        "Category",
        categories
    )

    photos = search_photos(
        query=search_query.strip(),
        category=selected_category
    )

    if not photos:
        st.info("No photos found.")
    else:
        columns = st.columns(3)

        for index, photo in enumerate(photos):
            with columns[index % 3]:
                try:
                    response = s3.get_object(
                        Bucket=bucket,
                        Key=photo["object_key"]
                    )

                    st.image(
                        response["Body"].read(),
                        use_container_width=True
                    )

                    st.subheader(photo["title"])

                    if photo["description"]:
                        st.write(photo["description"])

                    st.caption(f"Category: {photo['category']}")
                    st.caption(f"Tags: {photo['tags']}")
                    st.caption(f"Uploaded: {photo['timestamp']}")

                except Exception as error:
                    st.error(
                        f"Could not load {photo['title']}: {error}"
                    )