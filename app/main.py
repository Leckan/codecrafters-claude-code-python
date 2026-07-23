import argparse
import os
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

def call_api(message): 
    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

   

    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=message,
        tools=[read_file_tool_json]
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


        response = chat_response.choices[0].message
        response_message = chat_response.choices[0].message
        message_dict = {
            "role": response_message.role,
            "content": response_message.content,
        }

        if chat_response.choices[0].finish_reason == "tool_calls":
            message_dict["tool_calls"] = [
                {
                    "id": tool_call.id,
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                }
                for tool_call in response_message.tool_calls
            ]
        messages.append(message_dict)
        if chat_response.choices[0].finish_reason != "tool_calls":
            print(response.content)
            break




        #prompt = f"{chat_response.choices[0].message}"
        #messages.append({"role": "assistant", "content": prompt})
        #print(f"Assistant {counter}: {messages}")
        if chat_response.choices[0].finish_reason == "tool_calls":
            #print(f"Assistant {counter}: {chat_response.choices[0].message.content}")
            counter += 1
            #print(counter)
        
            for tool_call in chat_response.choices[0].message.tool_calls:
                #print(f"Tool call: {tool_call.function.name} with arguments: {tool_call.function.arguments}")
                if tool_call.function.name == "Read":
                    file_path = json.loads(tool_call.function.arguments).get("file_path")
                    if file_path is None:
                        raise RuntimeError("file_path argument is missing in tool call")
                    with open(file_path, "r") as f:
                        file_content = f.read()
                    #print(file_content)
                    messages.append({"role": "tool", "tool_call_id": tool_call.id, "content": file_content})
        else:
            print(chat_response.choices[0].message.content)
            #print("Done")
        finish_reason = chat_response.choices[0].finish_reason



if __name__ == "__main__":
    main()
