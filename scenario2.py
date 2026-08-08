import asyncio
import os

from autogen_agentchat.agents import AssistantAgent, UserProxyAgent
from autogen_agentchat.conditions import TextMentionTermination
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_ext.tools.mcp import StdioServerParams, McpWorkbench
from autogen_agentchat.ui import Console

os.environ["OPENAI_API_KEY"] = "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"
os.environ["JIRA URL"] = "https://masurkarshraddha.atlassian.net/"
os.environ["JIRA USERNAME"] = "masurkarshraddha705@gmail.com"
os.environ["JIRA PASSWORD"] = "ATATT3xFfGF0lf4lDQPY0_XzKPBDgUvIaFde4HKaRD5fQF7UwgVC7VOlczwzxt0fuaNFg_rMX3cSb4-6Yj52VKempF5D3nSyjjBxikslfrxssgafkpdvQ8cqtuRkaDJa6EpvODHP4Kujxkbx12vD929UXIBNuXCNHXSRYwhtXWFNVfANqMIIoM4=5DF755F2"
os.environ["JIRA PROJECT_FILTER"] = "IKEA"
os.environ["TOOLSETS"] = "all"  # Explicitly enable all Jira toolsets

# Also set normalized env var names (no spaces) for downstream use. This copies
# from the spaced keys if present so both naming styles work.
os.environ.setdefault("JIRA_URL", os.environ.get("JIRA URL", ""))
os.environ.setdefault("JIRA_USERNAME", os.environ.get("JIRA USERNAME", ""))
os.environ.setdefault("JIRA PASSWORD", os.environ.get("JIRA_PASSWORD", ""))
os.environ.setdefault("JIRA_PROJECT_FILTER", os.environ.get("JIRA PROJECT_FILTER", ""))

async def main():
    model_client = OpenAIChatCompletionClient(model="gpt-4o")

    # Provide a proper env mapping for the MCP subprocess. Use stable env var names
    # (keys shown here are what the subprocess will see) and populate them from
    # the values we stored earlier (those used keys contain spaces in this script).
    jira_server_params = StdioServerParams(
        command="uvx",
        args=["mcp-atlassian"],
        env={
            "JIRA_URL": os.environ["JIRA URL"],
            "JIRA_USERNAME": os.environ["JIRA USERNAME"],
            "JIRA PASSWORD": os.environ["JIRA PASSWORD"],
            "JIRA_PROJECT_FILTER": os.environ["JIRA PROJECT_FILTER"],
            "TOOLSETS": "all",
        },
    )

    jira_workbench = McpWorkbench(jira_server_params, model_client=model_client)

#Playwright Parameters
    playwright_server_parameters = StdioServerParams(
        command="npx",
        args=[
            "@playwright/mcp@latest"
        ]
    )

    playwright_workbench = McpWorkbench(playwright_server_parameters, model_client=model_client)


    async with jira_workbench as jira_wb,playwright_workbench as playwright_wb :
        Bug_Analyst = AssistantAgent(name = "BugAnalyst", model_client=model_client, workbench=jira_wb,
                        system_message=("""You are a Bug Analyst specializing in Jira defect analysis.
                        
                       Your task is as follows:
                       Goal - - Your role is to analyze defects and create comprehensive test scenarios.
                       
                      1. Retrieve and review the most recent **5 bugs** from the **IKEA Project** (Project Key: `IKEA`) in Jira.

                      2. Carefully read their descriptions and identify **recurring issues or common patterns**.

                      3. Based on these patterns, design a **detailed user flow** that exercises the core features of the application and can serve as a robust **smoke test scenario**
                       
                       
                       Be very specific in your smoke test design:
                       - Provide clear, step-by-step manual testing instructions based on the actual bug data.
                       - Include exact **URLs or page routes** to visit.
                       - IMPORTANT: Use the correct test URL: https://storedemo.testdino.com/ (NOT creditApplication)
                       - Describe **user actions** (clicks, form inputs, submissions).
                       - Clearly state the **expected outcomes or validations** for each step.
                       
                       If you detect **zero bugs** in the recent Jira query, attempt to re-query or note it clearly.

 

                        When your analysis and scenario preparation is complete:

                        - Clearly output the final smoke testing steps.

                        - Finally, write: **'HANDOFF TO AUTOMATION'** to signal completion of your analysis.

 

                        Thank you for your thorough analysis.

                    """) )

        Automation_Analyst = AssistantAgent(name = "AutomationAgent", model_client=model_client, workbench=playwright_wb ,
                                            system_message=(
                                                "You are a Playwright automation expert. Take the user flow from BugAnalyst "
                                                "and convert it into executable Playwright commands. "
                                                "Use Playwright MCP tools to execute the smoke test. "
                                                "IMPORTANT: Only use URLs provided by BugAnalyst (https://storedemo.testdino.com/ - NOT creditApplication). "
                                                "Execute the automated test step by step and report results clearly, including any errors or successes. "
                                                "Take screenshots at key points to document the test execution. "
                                                "Make sure expected results in the bug are validated in your flow. "
                                                "Important: Use browser_wait_for to wait for success/error messages, "
                                                "wait for buttons to change state (e.g., 'Applying...' to complete), "
                                                "verify expected outcomes as specified by BugAnalyst, "
                                                "always follow the exact timing and waiting instructions provided. "
                                                "Complete ALL steps before saying 'TESTING COMPLETE'. Execute each step fully, don't rush to completion.")
                                            )

        team = RoundRobinGroupChat(participants=[Bug_Analyst,Automation_Analyst],termination_condition=TextMentionTermination('TESTING COMPLETE'),)

        await Console(team.run_stream(task="BugAnalyst: \n"
                                      "IMPORTANT: You MUST fetch and analyze these specific Jira issues:\n"
                                      "1. IKEA-1 - Retrieve this issue using the Jira tools\n"
                                      "2. IKEA-2 - Retrieve this issue using the Jira tools\n"
                                      "Use the available Jira MCP tools to get the full details of these issues.\n"
                                      "Then design a comprehensive smoke test based on their requirements.\n"
                                      "Use real URLs like: https://storedemo.testdino.com/\n"
                                      "\nAutomationAgent:\n"
                                      "Once BugAnalyst provides the test flow, automate it using Playwright MCP and execute it."))


asyncio.run(main())