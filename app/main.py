import argparse
import json
import os
import sys

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    messages = [{"role": "user", "content": args.p}]

    print("Logs from your program will appear here!", file=sys.stderr)

    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
            tool_choice="auto", 
            tools=[
                {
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
                },
                {
                    "type": "function",
                    "function": {
                        "name": "Write",
                        "description": "Create a new file or overwrite an existing file with specified content",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "file_path": {
                                    "type": "string", 
                                    "description": "The path where the file should be saved"
                                },
                                "content": {
                                    "type": "string", 
                                    "description": "The text content to write into the file" 
                                }
                            },
                            "required": ["file_path", "content"]
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "List_Directory",
                        "description": "List all files and folders inside a specific directory path",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "directory_path": {
                                    "type": "string", 
                                    "description": "The path of the directory to explore" 
                                }
                            },
                            "required": ["directory_path"]
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "Web_Search",
                        "description": "Query an external search engine to fetch current, real-time web results",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {
                                    "type": "string", 
                                    "description": "The search keywords or question" 
                                },
                                "max_results": {
                                    "type": "integer", 
                                    "description": "The maximum number of search results to return", 
                                    "default": 5 
                                }
                            },
                            "required": ["query"]
                }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "Fetch_Webpage",
                        "description": "Download and extract the raw text content or HTML from a specific URL",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "url": {
                                    "type": "string", 
                                    "description": "The full URL of the webpage to fetch" 
                                }
                            },
                            "required": ["url"]
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "Execute_Python",
                        "description": "Run a snippet of Python code in a sandboxed environment and return stdout",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "code": {
                                    "type": "string", 
                                    "description": "The valid Python script or expression to execute" 
                                }
                            },
                            "required": ["code"]
                        }
                    }
                }
            ]
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        message = chat.choices[0].message
        
        messages.append(message)

        if message.tool_calls:
            for tool_call in message.tool_calls:
                function_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)
                tool_result = ""

                if function_name == "Read":
                    file_path = arguments.get("file_path")
                    try:
                        with open(file_path, "r", encoding="utf-8") as f:
                            tool_result = f.read()
                    except Exception as e:
                        tool_result = f"Error reading file: {e}"

                elif function_name == "Write":
                    file_path = arguments.get("file_path")
                    content = arguments.get("content")
                    try:
                        parent_dir = os.path.dirname(file_path)
                        if parent_dir and not os.path.exists(parent_dir):
                            os.makedirs(parent_dir, exist_ok=True)

                        with open(file_path, "w", encoding="utf-8") as f:
                            f.write(content)
                        tool_result = "Success: file written successfully."
                    except Exception as e:
                        tool_result = f"Error writing file: {e}"

                elif function_name == "Execute_Python":
                    code = arguments.get("code")
                    try:
                        import io
                        import contextlib
                        f = io.StringIO()
                        with contextlib.redirect_stdout(f):
                            try:
                                res = eval(code)
                                if res is not None:
                                    print(res)
                            except SyntaxError:
                                exec(code)
                        tool_result = f.getvalue().strip()
                    except Exception as e:
                        tool_result = f"Error executing python: {e}"
                
                else:
                    tool_result = f"Tool {function_name} execution logic not implemented yet."

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": function_name,
                    "content": tool_result
                })
        else:
            if message.content is not None:
                print(message.content.strip(), end="")
            break


if __name__ == "__main__":
    main()
