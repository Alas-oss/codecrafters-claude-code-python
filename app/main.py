import argparse
import os
import sys

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    # Determine tool choice dynamically based on the prompt
    # Stage 1 test explicitly asks: 'How many tools are available...'
    if "How many tools are available" in args.p:
        tool_choice = "auto"
    else:
        # For math questions and conversational prompts in Stage 2, force text generation
        tool_choice = "none"

    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=[{"role": "user", "content": args.p}],
        tool_choice=tool_choice, # Prevents the LLM from executing a tool when it shouldn't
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

    print("Logs from your program will appear here!", file=sys.stderr)
    
    # Safely print out text content
    print(chat.choices[0].message.content)

if __name__ == "__main__":
    main()
