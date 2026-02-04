import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import os
from tkinter import Label, StringVar, ttk
from tkinterdnd2 import DND_FILES, TkinterDnD
from google.cloud import storage
import tkinter.simpledialog as sd
import tkinter.messagebox as mb

# from scraper.run_scraper import scrape_domain
from scraper.run_scraper import scrape_domain   # cloud version

BUCKET_NAME = "rag-tenants-galaxiq"
TENANT_ROOT = "tenants"

os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "creds/gcp_service_key.json"

client = storage.Client()
bucket = client.bucket(BUCKET_NAME)

def load_tenants_from_gcs():
    tenants = []

    blobs = client.list_blobs(
        BUCKET_NAME,
        prefix=f"{TENANT_ROOT}/",
        delimiter="/"
    )

    for page in blobs.pages:
        for prefix in page.prefixes:
            parts = prefix.split("/")
            if len(parts) >= 2 and parts[1] != "":
                tenants.append(parts[1])

    return sorted(list(set(tenants)))


#  CREATE TENANT FOLDERS
def create_tenant_structure(tenant_id):
    raw_folder = f"{TENANT_ROOT}/{tenant_id}/raw/"
    scraped_folder = f"{TENANT_ROOT}/{tenant_id}/scraped_data/"

    bucket.blob(raw_folder).upload_from_string("")
    bucket.blob(scraped_folder).upload_from_string("")   # NEW

    print(f"Created folder: {raw_folder}")
    print(f"Created folder: {scraped_folder}")


#ALWAYS UPLOAD TO RAW
def upload_to_gcs_raw(tenant_id, file_path):
    file_name = os.path.basename(file_path)
    destination = f"{TENANT_ROOT}/{tenant_id}/raw/{file_name}"

    bucket.blob(destination).upload_from_filename(file_path)
    return f"gs://{BUCKET_NAME}/{destination}"


#NEW: SCRAPE WEBSITE
def scrape_for_tenant(tenant_id):
    url = sd.askstring("Scrape Website", "Enter domain (e.g. https://example.com):")
    if not url:
        mb.showwarning("Cancelled", "No URL entered.")
        return

    try:
        from scraper.run_scraper import scrape_domain   
        scrape_domain(tenant_id, url)                    
        mb.showinfo("Success", f"Website scraped and stored in scraped_data/")
    except Exception as e:
        mb.showerror("Scraping Error", str(e))


#  MAIN UI APP
def start_drag_drop_ui():
    root = TkinterDnD.Tk()
    root.title("Tenant File Uploader + Web Scraper")
    root.geometry("650x520")

    tenants = load_tenants_from_gcs()
    tenants.append("➕ Create New Tenant…")

    selected_tenant = StringVar(value="Select Tenant")

    ttk.Label(root, text="Select Tenant:", font=("Arial", 11)).pack(pady=5)

    tenant_dropdown = ttk.Combobox(
        root,
        values=tenants,
        textvariable=selected_tenant,
        state="readonly",
    )
    tenant_dropdown.pack()

    #CREATE NEW TENANT 
    def create_new_tenant():
        name = sd.askstring("New Tenant", "Enter tenant/company name:")

        if not name:
            mb.showwarning("Cancelled", "Tenant creation cancelled.")
            selected_tenant.set("Select Tenant")
            return

        tenant_id = name.lower().replace(" ", "_")

        if tenant_id in load_tenants_from_gcs():
            mb.showerror("Error", f"Tenant '{tenant_id}' already exists.")
            return

        create_tenant_structure(tenant_id)

        updated = load_tenants_from_gcs()
        updated.append("➕ Create New Tenant…")
        tenant_dropdown["values"] = updated
        selected_tenant.set(tenant_id)

        mb.showinfo("Success", f"Tenant '{tenant_id}' created!")

    def on_tenant_change(event):
        if selected_tenant.get() == "➕ Create New Tenant…":
            create_new_tenant()

    tenant_dropdown.bind("<<ComboboxSelected>>", on_tenant_change)

    #  SCRAPE BUTTON
    scrape_btn = ttk.Button(
        root,
        text="Scrape Website for Tenant",
        command=lambda: scrape_for_tenant(selected_tenant.get())
    )
    scrape_btn.pack(pady=10)

    # DRAG-DROP UI 
    drop_area = Label(
        root,
        text="Drag & Drop ANY files here\n(All files go to raw/ folder)",
        background="#f0f0f0",
        relief="solid",
        width=60,
        height=15,
    )
    drop_area.pack(pady=20)

    status = StringVar()
    ttk.Label(root, textvariable=status, wraplength=600).pack()

    # FILE DROP HANDLER 
    def on_drop(event):
        tenant = selected_tenant.get()

        if tenant in ("Select Tenant", "➕ Create New Tenant…"):
            mb.showerror("Select Tenant", "Please select or create a tenant first.")
            return

        files = root.splitlist(event.data)
        uploaded, errors = [], []

        for f in files:
            path = f.strip("{}")
            try:
                url = upload_to_gcs_raw(tenant, path)
                uploaded.append(url)
            except Exception as e:
                errors.append(f"{path} -> {e}")

        msg = ""
        if uploaded:
            msg += "Uploaded to RAW:\n" + "\n".join(uploaded) + "\n\n"
        if errors:
            msg += "Errors:\n" + "\n".join(errors)

        status.set(msg or "Done.")

    drop_area.drop_target_register(DND_FILES)
    drop_area.dnd_bind("<<Drop>>", on_drop)

    root.mainloop()


if __name__ == "__main__":
    start_drag_drop_ui()
