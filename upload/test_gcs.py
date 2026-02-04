from google.cloud import storage
from dotenv import load_dotenv
load_dotenv()

client = storage.Client()
print("Project:", client.project)
