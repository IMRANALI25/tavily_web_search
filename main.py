import os, asyncio
from typing import List, Dict
from openai import (
    AsyncOpenAI,
    OpenAIError,
    BadRequestError,
    AuthenticationError,
    RateLimitError,
    APIError,
)
from dotenv import load_dotenv, find_dotenv
from agents import (
    Agent,
    Runner,
    OpenAIChatCompletionsModel,
    set_tracing_disabled,
    function_tool,
)
from tavily import AsyncTavilyClient

set_tracing_disabled(True)
load_dotenv(find_dotenv())

gemini_api_key = os.getenv("GEMINI_API_KEY")

if not gemini_api_key:
    raise ValueError("GEMINI_API_KEY environment variable is not set.")
    print("Program execution stopped... waiting for GEMINI_API_KEY to be set.")
    exit(1)

tavily_api_key = os.getenv("TAVILY_API_KEY")
if not tavily_api_key:
    raise ValueError("TAVILY_API_KEY environment variable is not set.")
    print("Program execution stopped... waiting for TAVILY_API_KEY to be set.")
    exit(1)

tavily_client = AsyncTavilyClient(api_key=tavily_api_key)

# 1.Client Provider
client: AsyncOpenAI = AsyncOpenAI(
    api_key=gemini_api_key,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)

# 2. Model
model: OpenAIChatCompletionsModel = OpenAIChatCompletionsModel(
    openai_client=client, model="gemini-2.5-flash"
)
# 3. Agent Config
# Todo


def get_search_query():
    user_input = ""

    print("Press 'q' to quit from web searching...")
    user_input = input("Enter your query: ")

    if not user_input:
        print("No input provided. Exiting...")
        exit(0)
    elif user_input == "q":
        print("Agent is exiting from web searching...")
        exit(0)
    else:
        return user_input


print("Welcome to the Search Agent!")
print("You can ask me anything, and I will search the web for you.")


def transformed_response_data(response):
    print(f"\n🔎 Query: {response['query']}\n")

    for i, result in enumerate(response["results"], start=1):
        print(f"{i}. {result['title']}")
        print(f"   📌 URL: {result['url']}")
        snippet = (
            result["content"][:200] + "..."
            if len(result["content"]) > 200
            else result["content"]
        )
        print(f"   📝 {snippet}\n")


@function_tool
async def search(query: str) -> str:
    try:
        print("Tavily Search Output")
        print("Searching the web for:", query)

        response = await tavily_client.search(query)

        # Human Readable Format
        data = transformed_response_data(response)
        return data

    except OpenAIError as e:
        print(f"An openai module error occurred: {e.body}")
    except BadRequestError as e:
        print(f"Bad request error occurred: {e.body}")
    except Exception as e:
        print(f"An unexpected error occurred: {e.body}")

    except AuthenticationError:
        print("Invalid API key!")

    except RateLimitError:
        print("Too many requests!")

    except APIError as e:
        print("General API error:", e)

    except Exception as e:
        print("Unexpected error:", e)


# 4. Agent
search_agent: Agent = Agent(name="Search Agent", model=model, tools=[search])


async def get_data():
    query = get_search_query()
    while query != "q":
        runner = await Runner.run(search_agent, query)
        # print(runner.final_output)

        print("Search completed.")
        # Ask for another search query or quit
        print("Search again, Press (y) or Press (q) to quit!.")
        if input().lower() == "y":
            query = get_search_query()
        else:
            print("Search Agent stop searching. Goodbye!!!!!")
            exit(0)


if __name__ == "__main__":
    #     get_data()
    asyncio.run(get_data())
