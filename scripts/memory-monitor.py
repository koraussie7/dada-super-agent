#!/usr/bin/env python3
"""
Memory Purge Cron — checks Hermes memory usage.
If > 60%, saves all memory to Obsidian, then clears memory.
Runs as cronjob script with no_agent=True (delivers stdout verbatim).
"""
import json, os, sys, subprocess, re

# Can't directly access Hermes internal memory from script
# So this is a data-collection script that outputs the check result
# The actual purge is done by the agent in cronjob prompt mode

# Get memory usage by checking from a dummy add attempt
# We can't directly read hermes_tools from a cron script
# So this script just pings and the agent handles the rest

print("MEMORY_CHECK")
