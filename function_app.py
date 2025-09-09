import logging
import os
import azure.functions as func
from azure.storage.blob import BlobServiceClient
from openai import OpenAI

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Define Function App
app = func.FunctionApp()

@app.function_name(name="SummarizeText")
@app.blob_trigger(arg_name="myblob", path="input-texts/{name}", connection="AzureWebJobsStorage")
def summarize_text(myblob: func.InputStream):
    logging.info(f"Processing blob: {myblob.name}, Size: {myblob.length} bytes")

    # Read input text
    input_text = myblob.read().decode("utf-8")

    # Call OpenAI Chat Completions API
    response = client.chat.completions.create(
        model="gpt-4o-mini",   # change model if needed
        messages=[
            {"role": "system", "content": "You are a helpful assistant that summarizes text."},
            {"role": "user", "content": f"Summarize this:\n{input_text}"}
        ],
        max_tokens=300
    )

    summary = response.choices[0].message.content.strip()

    # Connect to Azure Blob Storage
    blob_service_client = BlobServiceClient.from_connection_string(
        os.getenv("AzureWebJobsStorage")  # same connection string as function binding
    )

    # Ensure output container exists
    output_container = "summaries"
    try:
        blob_service_client.create_container(output_container)
        logging.info(f"Created container '{output_container}'")
    except Exception:
        logging.info(f"Container '{output_container}' already exists")

    # Create unique output file name
    file_name = os.path.basename(myblob.name)  # e.g. startup-idea.txt
    summary_file_name = f"{file_name}-summary.txt"

    # Upload summary
    container_client = blob_service_client.get_container_client(output_container)
    container_client.upload_blob(
        name=summary_file_name,
        data=summary,
        overwrite=True
    )

    logging.info(f"Summary saved as '{summary_file_name}' in '{output_container}' container")
