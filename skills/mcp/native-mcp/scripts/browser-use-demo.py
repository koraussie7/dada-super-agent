#!/usr/bin/env python3
"""
Browser Use — AI-driven browser automation demo.
Requires: pip install browser-use langchain-openai

Usage:
  Set OPENAI_API_KEY and OPENAI_BASE_URL for your LLM provider.
  Then run: python scripts/browser-use-demo.py

The browser-use library wraps Playwright to let an LLM drive a
browser agentically: navigate, click, type, extract, and reason
about page content in a loop.

Dependencies installed via: uv pip install browser-use langchain-openai
Browser (Chromium) handled by Playwright (bundled with Hermes).
"""
import os, asyncio
from browser_use import Agent
from browser_use.browser.browser import Browser, BrowserConfig
from langchain_openai import ChatOpenAI

async def main():
    llm = ChatOpenAI(
        model=os.getenv("MYTHOS_MODEL", "deepseek-v4-flash"),
        api_key=os.getenv("OPENAI_API_KEY", os.getenv("OPENCODE_GO_API_KEY", "")),
        base_url=os.getenv("OPENAI_BASE_URL", "https://opencode.ai/zen/go/v1"),
        temperature=0.0,
    )
    browser = Browser(
        config=BrowserConfig(
            headless=True,
            chrome_instance_path="/usr/bin/chromium-browser",
        )
    )
    agent = Agent(
        task="Go to google.com, search for 'Hermes Agent Nous Research', and return the first result URL",
        llm=llm,
        browser=browser,
    )
    result = await agent.run()
    print(f"Result: {result}")
    await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
