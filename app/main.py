import argparse
import os
import sys
import json

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

read_file_tool_json = {
  "type": "function",
  "function": {
    "name": "Read",
    "description": "Read and return the contents of a file",
    "parameters": {
      "type": "object",
      "properties": {
        "file_path": {
          "type": "string",
          "description": "The path to the file to read"
        }
      },
      "required": ["file_path"]
    }
  }
}

def main():
    print("Starting the program...")
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    p.add_argument('file_contents', required=False)
    

    args = p.parse_args()
    full_prompt = (
        f"{args.p}\n\n"
        f"--- START OF FILE CONTENTS ---\n"
        f"{args.file_contents}\n"
        f"--- END OF FILE CONTENTS ---"
    )

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=[{"role": "user", "content": full_prompt}],
        tools=[read_file_tool_json]
    )

    print("Chat response received:", file=sys.stderr)

    if not chat.choices or len(chat.choices) == 0:
        print("No choices in response:", file=sys.stderr)
        raise RuntimeError("no choices in response")

    print("Number of choices in response:", len(chat.choices), file=sys.stderr)

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

    # TODO: Uncomment the following line to pass the first stage
    print(chat.choices[0].message.content)

    if chat.choices[0].finish_reason == "tool_call":
        print("Tool call detected, executing the tool...", file=sys.stderr)

        tool_call = chat.choices[0].message.tool_calls[0]
        if tool_call.function.name == "Read":
            print("Executing Read tool...", file=sys.stderr)
            file_path = json.loads(tool_call.function.arguments).get("file_path")
            if not file_path:
                raise RuntimeError("file_path argument is missing in tool call")
            with open(file_path, "r" , encoding="utf-8") as f:
                file_content = f.read()
            print(file_content)
    else:
        print(chat.choices[0].message.content)
    print("Program finished.")




if __name__ == "__main__":
    main()
