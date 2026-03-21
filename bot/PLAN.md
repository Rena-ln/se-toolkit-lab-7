# SE Toolkit Bot - Development Plan

## Overview

This document describes the implementation plan for the SE Toolkit Telegram bot. The bot provides a conversational interface to the Learning Management System (LMS), allowing students to check their scores, view available labs, and ask questions using natural language.

## Architecture

The bot follows a layered architecture with clear separation of concerns:

1. Entry Point (bot.py) - Handles Telegram polling and --test mode for offline verification
2. Handlers (handlers/) - Pure functions that process commands and return text responses. No Telegram dependency.
3. Services (services/) - External API clients (LMS API, LLM API) with proper error handling
4. Configuration (config.py) - Environment variable loading from .env.bot.secret

## Task 1: Scaffold (Current)

- Create bot/ directory structure
- Implement --test mode for offline handler testing
- Create placeholder handlers for /start, /help, /health, /labs, /scores
- Write pyproject.toml with dependencies
- Document the plan in PLAN.md

## Task 2: Backend Integration

- Implement LMSAPIClient service with Bearer token authentication
- Update /health handler to check backend status via API
- Update /labs handler to fetch real lab data from /items endpoint
- Update /scores handler to query scores by lab ID
- Add error handling for network failures and API errors

## Task 3: LLM Intent Routing

- Implement LLMClient service for tool calling
- Create tool descriptions for each handler
- Add natural language intent router - LLM decides which tool to call based on user input
- Support queries like what labs are available and show my scores for lab 4
- The key insight: tool description quality matters more than prompt engineering

## Task 4: Docker Deployment

- Create Dockerfile for the bot
- Configure Docker Compose networking (containers use service names, not localhost)
- Set up environment variables for Docker deployment
- Handle host.docker.internal for reaching host services
- Deploy and verify end-to-end functionality

## Testing Strategy

- Test mode: uv run bot.py --test /command verifies handlers without Telegram
- Unit tests: Future tests for individual handlers
- Integration tests: Verify API client with real backend
- Manual testing: Telegram bot interaction after deployment

## Key Design Decisions

1. Testable handlers: Handlers are pure functions - same logic works from --test, tests, or Telegram
2. Environment-based config: Secrets never committed, loaded from .env.bot.secret
3. Async API client: httpx async client for efficient concurrent requests
4. Bearer auth: LMS API uses Authorization: Bearer key header

