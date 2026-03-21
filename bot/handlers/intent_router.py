"""Intent-based natural language router using LLM tool calling."""

import sys
from typing import Any, Dict, List, Optional

from services.lms_api import LMSAPIClient


# Tool definitions for LLM - all 9 backend endpoints as callable tools
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_items",
            "description": "Get list of all labs and tasks. Use this to see what labs are available.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_learners",
            "description": "Get list of enrolled students and their groups. Use this to see how many students are enrolled.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_scores",
            "description": "Get score distribution (4 buckets) for a specific lab.",
            "parameters": {
                "type": "object",
                "properties": {
                    "lab": {
                        "type": "string",
                        "description": "Lab identifier, e.g. 'lab-01', 'lab-04'",
                    }
                },
                "required": ["lab"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_pass_rates",
            "description": "Get per-task average pass rates and attempt counts for a specific lab.",
            "parameters": {
                "type": "object",
                "properties": {
                    "lab": {
                        "type": "string",
                        "description": "Lab identifier, e.g. 'lab-01', 'lab-04'",
                    }
                },
                "required": ["lab"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_timeline",
            "description": "Get submission timeline (submissions per day) for a specific lab.",
            "parameters": {
                "type": "object",
                "properties": {
                    "lab": {
                        "type": "string",
                        "description": "Lab identifier, e.g. 'lab-01', 'lab-04'",
                    }
                },
                "required": ["lab"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_groups",
            "description": "Get per-group performance (scores and student counts) for a specific lab.",
            "parameters": {
                "type": "object",
                "properties": {
                    "lab": {
                        "type": "string",
                        "description": "Lab identifier, e.g. 'lab-01', 'lab-04'",
                    }
                },
                "required": ["lab"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_top_learners",
            "description": "Get top N learners by score for a specific lab.",
            "parameters": {
                "type": "object",
                "properties": {
                    "lab": {
                        "type": "string",
                        "description": "Lab identifier, e.g. 'lab-01', 'lab-04'",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Number of top learners to return, e.g. 5",
                    },
                },
                "required": ["lab", "limit"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_completion_rate",
            "description": "Get completion rate percentage for a specific lab.",
            "parameters": {
                "type": "object",
                "properties": {
                    "lab": {
                        "type": "string",
                        "description": "Lab identifier, e.g. 'lab-01', 'lab-04'",
                    }
                },
                "required": ["lab"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "trigger_sync",
            "description": "Trigger ETL sync to refresh data from autochecker. Use when user asks to update or refresh data.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
]

# System prompt for the LLM
SYSTEM_PROMPT = """You are an assistant for a Learning Management System (LMS). You have access to tools that let you query data about labs, students, scores, and pass rates.

When the user asks a question:
1. First, understand what information they need
2. Call the appropriate tool(s) to get that information
3. Once you have the tool results, summarize the data in a clear, helpful way

Tool calling format:
- To call a tool, respond with a tool_call object specifying the tool name and arguments
- After receiving tool results, use them to answer the user's question

Available tools:
- get_items: List all labs and tasks
- get_learners: List enrolled students
- get_scores: Get score distribution for a lab
- get_pass_rates: Get pass rates for a lab
- get_timeline: Get submission timeline for a lab
- get_groups: Get per-group performance for a lab
- get_top_learners: Get top N learners for a lab
- get_completion_rate: Get completion rate for a lab
- trigger_sync: Refresh data from autochecker

Examples:
- "what labs are available?" → call get_items()
- "show me scores for lab 4" → call get_pass_rates(lab="lab-04")
- "who are the top 5 students in lab 4?" → call get_top_learners(lab="lab-04", limit=5)
- "which lab has the lowest pass rate?" → call get_items(), then get_pass_rates() for each lab, then compare
- "hello" → respond with a friendly greeting and offer to help with lab data

Always be helpful and provide specific data when available. If you don't understand the question, ask for clarification or suggest what you can help with.
"""


class IntentRouter:
    """Routes natural language queries to LLM tools and executes them."""

    def __init__(self, lms_client: LMSAPIClient, llm_client: Any):
        self.lms_client = lms_client
        self.llm_client = llm_client

    async def route(self, user_message: str) -> str:
        """
        Route a user message through the LLM tool calling loop.

        Args:
            user_message: The user's natural language query

        Returns:
            The final response to send to the user
        """
        # Initialize conversation with system prompt and user message
        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ]

        # Tool calling loop - iterate up to 5 times to prevent infinite loops
        max_iterations = 5
        for iteration in range(max_iterations):
            # Call LLM to get response or tool calls
            response = await self.llm_client.chat(messages, tools=TOOL_DEFINITIONS)

            # Check if LLM wants to call any tools
            tool_calls = response.get("tool_calls", [])

            if not tool_calls:
                # No tool calls - LLM has a final answer
                return response.get("content", "I'm not sure how to help with that.")

            # Execute tool calls and collect results
            tool_results = []
            for tool_call in tool_calls:
                function = tool_call.get("function", {})
                tool_name = function.get("name", "")
                tool_args_str = function.get("arguments", "{}")

                # Parse arguments (LLM may return them as a JSON string)
                import json

                try:
                    tool_args = json.loads(tool_args_str)
                except (json.JSONDecodeError, TypeError):
                    tool_args = {}

                print(f"[tool] LLM called: {tool_name}({tool_args})", file=sys.stderr)

                # Execute the tool
                result = await self._execute_tool(tool_name, tool_args)
                print(f"[tool] Result: {result[:100]}...", file=sys.stderr)

                # Add tool result to messages for LLM to see
                tool_results.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.get("id", ""),
                        "content": result,
                    }
                )

            # Add assistant's tool calls and results to conversation
            messages.append(
                {
                    "role": "assistant",
                    "tool_calls": tool_calls,
                }
            )
            messages.extend(tool_results)

            print(
                f"[summary] Feeding {len(tool_results)} tool result(s) back to LLM",
                file=sys.stderr,
            )

        # If we reach here, the LLM didn't produce a final answer
        return "I'm having trouble processing your request. Please try rephrasing."

    async def _execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        Execute a tool and return its result as a string.

        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments as a dict

        Returns:
            String representation of the tool result
        """
        try:
            if tool_name == "get_items":
                success, result = await self.lms_client.get_labs()
                if success:
                    labs = result
                    return f"{len(labs)} labs available: " + ", ".join(
                        f"{lab.get('id', 'unknown')}: {lab.get('title', 'Untitled')}"
                        for lab in labs
                    )
                else:
                    return f"Error: {result}"

            elif tool_name == "get_learners":
                success, result = await self.lms_client.get_learners()
                if success:
                    learners = result
                    return f"{len(learners)} learners enrolled."
                else:
                    return f"Error: {result}"

            elif tool_name == "get_scores":
                lab = arguments.get("lab", "")
                success, result = await self.lms_client.get_scores(lab)
                if success:
                    scores = result
                    lines = []
                    for bucket in scores:
                        label = bucket.get("label", "Unknown")
                        count = bucket.get("count", 0)
                        lines.append(f"{label}: {count} students")
                    return f"Score distribution for {lab}: " + ", ".join(lines)
                else:
                    return f"Error: {result}"

            elif tool_name == "get_pass_rates":
                lab = arguments.get("lab", "")
                success, result = await self.lms_client.get_pass_rates(lab)
                if success:
                    rates = result
                    lines = []
                    for task in rates:
                        task_name = task.get("task", "Unknown task")
                        avg = task.get("average", 0) * 100
                        attempts = task.get("attempts", 0)
                        lines.append(f"{task_name}: {avg:.1f}% ({attempts} attempts)")
                    return "Pass rates: " + "; ".join(lines)
                else:
                    return f"Error: {result}"

            elif tool_name == "get_timeline":
                lab = arguments.get("lab", "")
                success, result = await self.lms_client.get_timeline(lab)
                if success:
                    timeline = result
                    if isinstance(timeline, list) and len(timeline) > 0:
                        total = sum(item.get("count", 0) for item in timeline)
                        return f"Timeline for {lab}: {total} total submissions across {len(timeline)} days."
                    return f"Timeline for {lab}: No submission data."
                else:
                    return f"Error: {result}"

            elif tool_name == "get_groups":
                lab = arguments.get("lab", "")
                success, result = await self.lms_client.get_groups(lab)
                if success:
                    groups = result
                    lines = []
                    for group in groups:
                        group_name = group.get("group", "Unknown")
                        avg = group.get("average", 0) * 100
                        count = group.get("count", 0)
                        lines.append(f"{group_name}: {avg:.1f}% avg ({count} students)")
                    return f"Group performance for {lab}: " + "; ".join(lines)
                else:
                    return f"Error: {result}"

            elif tool_name == "get_top_learners":
                lab = arguments.get("lab", "")
                limit = arguments.get("limit", 5)
                success, result = await self.lms_client.get_top_learners(lab, limit)
                if success:
                    learners = result
                    lines = []
                    for learner in learners:
                        name = learner.get("name", "Unknown")
                        score = learner.get("score", 0) * 100
                        lines.append(f"{name}: {score:.1f}%")
                    return f"Top {len(learners)} learners for {lab}: " + "; ".join(
                        lines
                    )
                else:
                    return f"Error: {result}"

            elif tool_name == "get_completion_rate":
                lab = arguments.get("lab", "")
                success, result = await self.lms_client.get_completion_rate(lab)
                if success:
                    rate = result
                    if isinstance(rate, dict):
                        completion = rate.get("completion_rate", 0) * 100
                        return f"Completion rate for {lab}: {completion:.1f}%"
                    return f"Completion rate for {lab}: {result}"
                else:
                    return f"Error: {result}"

            elif tool_name == "trigger_sync":
                success, message = await self.lms_client.trigger_sync()
                if success:
                    return message
                else:
                    return f"Error: {message}"

            else:
                return f"Unknown tool: {tool_name}"

        except Exception as e:
            return f"Error executing {tool_name}: {str(e)}"
