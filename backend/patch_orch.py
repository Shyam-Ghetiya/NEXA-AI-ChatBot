import sys

with open("/Users/shyamghetiya/Desktop/original_chatbot/my_beautiful_chatbot/backend/orchestrator.py", "r") as f:
    text = f.read()

target = """                "2. If they ask about expenses, use your Expense Tracker Server tools.\\n"
                "3. For ANY OTHER general question or greeting, YOU MUST USE the normal_chat_tool. "
                "Do not attempt to answer directly if it doesn't fit the first two, always delegate to normal_chat_tool.\" """.strip()

replacement = """                "2. If they ask about expenses, use your Expense Tracker Server tools.\\n"
                "3. If they ask about factual info, celebrities, internet, or history, use the web_search_tool.\\n"
                "4. For ANY OTHER general question or greeting, YOU MUST USE the normal_chat_tool. "
                "Do not attempt to answer directly if it doesn't fit the first three, always delegate to normal_chat_tool.\" """.strip()

if target in text:
    with open("/Users/shyamghetiya/Desktop/original_chatbot/my_beautiful_chatbot/backend/orchestrator.py", "w") as f:
        f.write(text.replace(target, replacement))
    print("PATCHED")
else:
    print("TARGET NOT FOUND. Let's print out the exact string matching expenses.")
    lines = [L for L in text.split('\\n') if "Expense" in L or "normal_chat" in L]
    print(lines)

