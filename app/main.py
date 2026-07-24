import argparse
import os
import subprocess
import sys
import json 
from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")
client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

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

write_file_tool_json = {
  "type": "function",
  "function": {
    "name": "Write",
    "description": "Write content to a file",
    "parameters": {
      "type": "object",
      "required": ["file_path", "content"],
      "properties": {
        "file_path": {
          "type": "string",
          "description": "The path of the file to write to"
        },
        "content": {
          "type": "string",
          "description": "The content to write to the file"
        }
      }
    }
  }
}

bash_tool_json = {
  "type": "function",
  "function": {
    "name": "Bash",
    "description": "Execute a shell command",
    "parameters": {
      "type": "object",
      "required": ["command"],
      "properties": {
        "command": {
          "type": "string",
          "description": "The command to execute"
        }
      }
    }
  }
}

def call_api(message): 
    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=message,
        tools=[read_file_tool_json, write_file_tool_json, bash_tool_json]
    )
    #print(f"Response: {chat}")
    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")
    return chat 


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    messages = [{"role": "user", "content": args.p}]
    finish_reason = "tool_calls"
    counter = 0


    while finish_reason == "tool_calls":
        chat_response = call_api(messages)
        #print(f"{counter}: Chat response: {chat_response}")
        #counter += 1
        response = chat_response.choices[0]
        response_message = chat_response.choices[0].message
        finish_reason = response.finish_reason

        message_dict = {
            "role": response_message.role,
            "content": response_message.content,
        }

        if response.finish_reason == "tool_calls":
            message_dict["tool_calls"] = [
                {
                    "id": tool_call.id,
                    "type": tool_call.type,
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                }
                for tool_call in response_message.tool_calls
            ]
        messages.append(message_dict)
    
        if response.finish_reason == "tool_calls":
            for tc in response.message.tool_calls:
                if tc.function.name == "Read":
                    arg_dict = json.loads(tc.function.arguments)
                    file_path = arg_dict["file_path"]
                    with open(file_path, "r") as f:
                        file_content = f.read()
                        messages.append({"role": "tool", "tool_call_id": tc.id, "content": file_content})
                elif tc.function.name == "Write":
                    arg_dict = json.loads(tc.function.arguments)
                    file_path = arg_dict["file_path"]
                    content = arg_dict["content"]
                    with open(file_path, "w") as f:
                        f.write(content)
                    messages.append({"role": "tool", "tool_call_id": tc.id, "content": "File written successfully."})
                elif tc.function.name == "Bash":
                    arg_dict = json.loads(tc.function.arguments)
                    command = arg_dict["command"]
                    try:
                        output = subprocess.run(command, shell=True, capture_output=True, text=True)
                        messages.append({"role": "tool", "tool_call_id": tc.id, "content": output.stdout})
                    except Exception as e:
                        messages.append({"role": "tool", "tool_call_id": tc.id, "content": f"Error executing command: {str(e)}"})
        else:
            print(response.message.content)



if __name__ == "__main__":
    main()
