# Step 0: Import modules and packages
import asyncio
import os
import certifi
from requests import Session
from youtube_transcript_api import YouTubeTranscriptApi
from agents import Agent, Runner, WebSearchTool, function_tool, ItemHelpers, trace
from openai import OpenAI
from dotenv import load_dotenv
from dataclasses import dataclass
from typing import List

# Step 1: Get OpenAI API Key
load_dotenv()
OPENAI_API_KEY=os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY)

# Step 2: Define tools for agents

  # Tool: Generate Social Media Content from transcript
@function_tool
def generate_content(video_transcript: str, social_media_platform: str):
  print(f"Generating social media content for {social_media_platform}...")
  
  client = OpenAI(api_key=OPENAI_API_KEY)
  
  response = client.responses.create(
    model="gpt-5-mini",
    input=[
      {
        "role": "user",
        "content": f"Here is a new video transcript: \n{video_transcript}\n\n"
                   f"Generate a social media post on my {social_media_platform} based on my provided video transcript.\n"
      }  
    ],
    max_output_tokens=2500
  )
  
  return response.output_text

# Step 3: Define agents
@dataclass
class Post:
  platform: str
  content: str

content_writer_agent = Agent(
  name="Content Writer Agent",
  instructions="""
    You are a content writer for a social media platform. You will be given a video transcript and a social media platforms.
    You will generate a social media post based on the video transcript and the social media platforms. 
    You may search the web for up-to-date information on the topic and fill in some useful details if needed.
  """,
  model="gpt-4o-mini",
  tools=[generate_content, WebSearchTool()],
  output_type=List[Post],
)

# Step 4: Define helper functions
  
  # Fetch transcript from a youtube video using the video id
def get_transcript(video_id: str) -> str:
  http_client = Session()

  # set custom header
  http_client.headers.update({"Accept-Encoding": "gzip, deflate"})

  http_client.verify = certifi.where()

  ytt_api = YouTubeTranscriptApi(http_client=http_client)

  fetched_transcript = ytt_api.fetch(video_id)
  # fetched_transcript yields FetchedTranscriptSnippet objects (attributes), not dicts
  # print(fetched_transcript)
  transcript_text = " ".join(snippet.text for snippet in fetched_transcript)
  return transcript_text

# Step 5: Run the agent

async def main():
  video_id = "KvLGDbU6PIk"
  transcript = get_transcript(video_id)
  
  msg = f"Generate a Linkedin post based on this video transcript: {transcript}"
  
  input_items = [{"content": msg, "role": "user"}]
  
  # Run content writer agent
  # Add trace to see Agent execution steps. Check out on 'https://platform.openai.com/traces'
  with trace("Writing Content"):
    result = await Runner.run(content_writer_agent, input_items)
    output = ItemHelpers.text_message_outputs(result.new_items)
    print("Generated Post: \n", output)
  
if __name__ == "__main__":
  asyncio.run(main())