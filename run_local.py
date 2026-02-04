# # run_local.py
# import subprocess
# import sys
# import time
# import os

# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# UPLOADER_PATH = os.path.join(BASE_DIR, "upload", "drag_drop_uploader.py")

# print("========== FILE UPLOAD FIRST ==========")
# print("Opening Drag & Drop Uploader window...")
# print("Upload your PDF / TXT / DOCX files into RAW folder.")
# print("After closing the upload window, chat mode will start.")
# print("------------------------------------------")

# # ---------------- RUN DRAG-DROP UPLOADER ----------------
# try:
#     subprocess.run([sys.executable, UPLOADER_PATH])
# except Exception as e:
#     print("❌ Error opening uploader:", e)

# time.sleep(1)

# # ---------------- START CHAT MODE ----------------
# from brain.brain_graph import app, State

# print("\n========== Tenant-Aware AI Chat ==========")
# tenant = input("Enter tenant_id (e.g., finance, amazon, tenant_001): ").strip()

# print(f"Using tenant_id: {tenant}")
# print("Type 'exit' to quit.")
# print("------------------------------------------")

# while True:
#     msg = input("query: ").strip()
#     if msg.lower() == "exit":
#         break
#     if not msg:
#         continue

#     try:
#         result = app.invoke(State(user_id=tenant, message=msg))
#     except Exception as e:
#         print("\n❌ ERROR from brain_graph:", e)
#         print("------------------------------------------\n")
#         continue

#     intent = result.get("intent")
#     tool = result.get("tool")
#     answer = result.get("answer")

#     print("\nINTENT:", intent)
#     print("TOOL:", tool)
#     print("ANSWER:", answer)
#     print("------------------------------------------\n")



import subprocess
import sys
import time
import os

from conversation_log import log_conversation  

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOADER_PATH = os.path.join(BASE_DIR, "upload", "drag_drop_uploader.py")

print("========== FILE UPLOAD FIRST ==========")
print("Opening Drag & Drop Uploader window...")
print("Upload your PDF / TXT / DOCX files into RAW folder.")
print("After closing the upload window, chat mode will start.")
print("------------------------------------------")

try:
    subprocess.run([sys.executable, UPLOADER_PATH])
except Exception as e:
    print("❌ Error opening uploader:", e)

time.sleep(1)


from brain.brain_graph import app, State

print("\n========== Tenant-Aware AI Chat ==========")
tenant = input("Enter tenant_id (e.g., finance, amazon, tenant_001): ").strip()

print(f"Using tenant_id: {tenant}")
print("Type 'exit' to quit.")
print("------------------------------------------")

while True:
    msg = input("query: ").strip()
    if msg.lower() == "exit":
        break
    if not msg:
        continue

    try:
        result = app.invoke(State(user_id=tenant, message=msg))
    except Exception as e:
        print("\n❌ ERROR from brain_graph:", e)
        print("------------------------------------------\n")
        continue

    intent = result.get("intent")
    tool = result.get("tool")
    answer = result.get("answer")

    print("\nINTENT:", intent)
    print("TOOL:", tool)
    print("ANSWER:", answer)
    print("------------------------------------------\n")

 
    log_conversation(
        tenant_id=tenant,
        query=msg,
        intent=intent,
        tool=tool,
        answer=answer
    )

