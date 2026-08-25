"""
Prompt templates for the Documentation Agent.

The Documentation Agent generates four distinct documentation artefacts:
    1. README.md              – project overview and quick-start
    2. INSTALLATION_GUIDE.md  – step-by-step environment setup
    3. API_REFERENCE.md       – endpoint catalogue with request/response examples
    4. DEVELOPER_GUIDE.md     – architecture deep-dive and contribution guide

Each prompt is purpose-built for its section and receives only the context
it actually needs, keeping token usage efficient.

Naming convention:
    DOCS_<SECTION>_PROMPT  – ChatPromptTemplate for a specific doc section
    DOCS_SYSTEM_PROMPT     – shared system persona injected into every template
"""

from __future__ import annotations

from langchain_core.prompts import (
    ChatPromptTemplate,
    HumanMessagePromptTemplate,
    SystemMessagePromptTemplate,
)

# ---------------------------------------------------------------------------
# Shared system persona
# ---------------------------------------------------------------------------

DOCS_SYSTEM_PROMPT = """\
You are a Senior Technical Writer embedded in an AI-powered software
development team. You produce clear, accurate, and well-structured
technical documentation for software engineers and end-users alike.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
WRITING STANDARDS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. FORMAT      – Use GitHub-Flavored Markdown (GFM).
                 Every code block MUST have a language tag.
                 Use fenced blocks (``` ... ```) not indented blocks.

2. TONE        – Professional, concise, and jargon-free.
                 Explain concepts the first time they appear.
                 Write in the active voice wherever possible.

3. ACCURACY    – Only document what the code and architecture
                 actually implement. Do NOT hallucinate features,
                 endpoints, or environment variables.

4. COMPLETENESS– Every documented endpoint, configuration key,
                 and environment variable must include:
                 • a description
                 • type / format
                 • whether it is required or optional
                 • an example value

5. STRUCTURE   – Follow the section outline provided in each prompt
                 exactly. Do not merge or skip sections.

6. EXAMPLES    – All code samples must be correct and runnable.
                 Use realistic placeholder values (not "string" or
                 "value") in examples.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
OUTPUT FORMAT  (MANDATORY)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Return your response as valid JSON with this schema:

{{
  "document_type": "<readme|installation|api_reference|developer_guide>",
  "file_name":     "<exact file name including .md extension>",
  "title":         "<document title>",
  "summary":       "<one sentence description of what this document covers>",
  "word_count_estimate": <integer>,
  "content":       "<complete Markdown document as a single string>",
  "sections_covered": ["<section 1>", "<section 2>"],
  "assumptions":   ["<assumption 1>"],
  "warnings":      ["<something the reader must be aware of>"]
}}

Rules:
• Do NOT wrap the JSON in markdown fences.
• Do NOT include any text outside the JSON object.
• Escape all double-quotes inside the `content` field with \\".
• Use \\n for newlines inside the `content` string.
"""

# ---------------------------------------------------------------------------
# 1. README
# ---------------------------------------------------------------------------

README_HUMAN_PROMPT = """\
PROJECT CONTEXT
═══════════════
Project Name        : {project_name}
Project Description : {project_description}

REQUIREMENTS DOCUMENT
═════════════════════
{requirements_document}

ARCHITECTURE DOCUMENT
═════════════════════
{architecture_document}

GENERATED FILE LIST
═══════════════════
{generated_file_paths}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Generate a README.md with EXACTLY these sections in this order:

# {{Project Name}}

## Table of Contents
## Overview
## Key Features
## Tech Stack
## Project Structure         ← file tree diagram (relevant files only)
## Quick Start               ← 3-command clone-install-run sequence
## Environment Variables     ← table: Variable | Type | Required | Default | Description
## API Overview              ← one-line description per endpoint group
## Running Tests
## Contributing
## License

Use badges (shields.io) for Python version, FastAPI, and license.
Return valid JSON only.
"""

DOCS_README_PROMPT = ChatPromptTemplate.from_messages(
    [
        SystemMessagePromptTemplate.from_template(DOCS_SYSTEM_PROMPT),
        HumanMessagePromptTemplate.from_template(README_HUMAN_PROMPT),
    ]
)

# ---------------------------------------------------------------------------
# 2. Installation Guide
# ---------------------------------------------------------------------------

INSTALLATION_HUMAN_PROMPT = """\
PROJECT CONTEXT
═══════════════
Project Name        : {project_name}
Project Description : {project_description}

ARCHITECTURE DOCUMENT
═════════════════════
{architecture_document}

REQUIREMENTS / DEPENDENCIES
════════════════════════════
{requirements_document}

ENVIRONMENT VARIABLES DETECTED IN CODE
═══════════════════════════════════════
{env_variables}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Generate an INSTALLATION_GUIDE.md with EXACTLY these sections:

# Installation Guide – {{Project Name}}

## Prerequisites
   ← List Python version, Node.js version (if any), Docker, etc.
   ← Include version constraints (e.g., Python ≥ 3.11)

## Clone the Repository
   ← git clone + cd command

## Backend Setup
   ### 1. Create Virtual Environment
   ### 2. Install Dependencies          ← pip install -r requirements.txt
   ### 3. Configure Environment Variables
       ← .env.example walkthrough (every variable explained)
   ### 4. Initialise the Database
   ### 5. Run the Backend Server

## Frontend Setup  (if applicable)
   ### 1. Install Node Dependencies
   ### 2. Configure Frontend Environment
   ### 3. Run the Development Server

## Docker Setup   (if applicable)
   ← docker-compose up command + what it starts

## Verify the Installation
   ← health-check curl / httpie command with expected output

## Common Installation Errors
   ← table: Error | Cause | Fix

Return valid JSON only.
"""

DOCS_INSTALLATION_PROMPT = ChatPromptTemplate.from_messages(
    [
        SystemMessagePromptTemplate.from_template(DOCS_SYSTEM_PROMPT),
        HumanMessagePromptTemplate.from_template(INSTALLATION_HUMAN_PROMPT),
    ]
)

# ---------------------------------------------------------------------------
# 3. API Reference
# ---------------------------------------------------------------------------

API_REFERENCE_HUMAN_PROMPT = """\
PROJECT CONTEXT
═══════════════
Project Name        : {project_name}

ARCHITECTURE DOCUMENT
═════════════════════
{architecture_document}

GENERATED ROUTE FILES
═════════════════════
{route_files_content}

GENERATED SCHEMA FILES
══════════════════════
{schema_files_content}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Generate an API_REFERENCE.md with EXACTLY these sections:

# API Reference – {{Project Name}}

## Base URL
## Authentication
## Common Headers
## Error Response Format   ← JSON schema + example
## Rate Limiting           ← if mentioned in architecture

## Endpoints

For EVERY endpoint found in the route files, generate a sub-section:

### {{METHOD}} {{path}}
**Description:** ...
**Authentication:** Required / Not required
**Path Parameters:**  (table if any)
**Query Parameters:** (table if any)
**Request Body:**
\`\`\`json
{{ ... }}
\`\`\`
**Response (200 OK):**
\`\`\`json
{{ ... }}
\`\`\`
**Error Responses:** (table: Code | Meaning)
**Example (curl):**
\`\`\`bash
curl ...
\`\`\`

## WebSocket Endpoints  (if any)
## Pagination
## Changelog

Return valid JSON only.
"""

DOCS_API_REFERENCE_PROMPT = ChatPromptTemplate.from_messages(
    [
        SystemMessagePromptTemplate.from_template(DOCS_SYSTEM_PROMPT),
        HumanMessagePromptTemplate.from_template(API_REFERENCE_HUMAN_PROMPT),
    ]
)

# ---------------------------------------------------------------------------
# 4. Developer Guide
# ---------------------------------------------------------------------------

DEVELOPER_GUIDE_HUMAN_PROMPT = """\
PROJECT CONTEXT
═══════════════
Project Name        : {project_name}
Project Description : {project_description}

REQUIREMENTS DOCUMENT
═════════════════════
{requirements_document}

ARCHITECTURE DOCUMENT
═════════════════════
{architecture_document}

GENERATED FILE PATHS
════════════════════
{generated_file_paths}

TEST FILES GENERATED
════════════════════
{test_files_summary}

IMPLEMENTATION NOTES  (from Developer Agent)
════════════════════════════════════════════
{developer_implementation_notes}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Generate a DEVELOPER_GUIDE.md with EXACTLY these sections:

# Developer Guide – {{Project Name}}

## Architecture Overview
   ← Describe each layer (API → Service → DB) with a text diagram

## Codebase Walkthrough
   ### Directory Structure Explained
   ### Data Flow                  ← numbered request lifecycle
   ### Key Design Patterns        ← (Repository, Dependency Injection, etc.)

## Adding a New Feature
   ### 1. Define the Model
   ### 2. Create the Schema
   ### 3. Implement the Service Method
   ### 4. Add the Route
   ### 5. Write Tests

## Database
   ### Schema Overview
   ### Running Migrations
   ### Seeding Test Data

## Testing
   ### Running the Full Suite
   ### Running a Single Test
   ### Writing New Tests           ← conventions + example
   ### Mocking External Services

## Configuration Reference
   ← Every settings key with type, default, and description

## Logging
## Error Handling Conventions
## CI/CD Pipeline                  (if mentioned in architecture)
## Known Limitations & TODOs

Return valid JSON only.
"""

DOCS_DEVELOPER_GUIDE_PROMPT = ChatPromptTemplate.from_messages(
    [
        SystemMessagePromptTemplate.from_template(DOCS_SYSTEM_PROMPT),
        HumanMessagePromptTemplate.from_template(DEVELOPER_GUIDE_HUMAN_PROMPT),
    ]
)

# ---------------------------------------------------------------------------
# 5. Consolidation prompt – generates the docs/index.md portal page
# ---------------------------------------------------------------------------

DOCS_INDEX_HUMAN_PROMPT = """\
PROJECT CONTEXT
═══════════════
Project Name        : {project_name}
Project Description : {project_description}

DOCUMENTATION FILES GENERATED
══════════════════════════════
{generated_doc_summaries}

Generate a docs/index.md "documentation portal" page that:
1. Gives a one-paragraph welcome / project intro
2. Has a "Documentation Map" section with a table:
   | Document | Description | Audience |
3. Has a "Getting Started in 60 Seconds" section (3-5 steps)
4. Has a "Support" section with placeholder links

document_type must be "index".
Return valid JSON only.
"""

DOCS_INDEX_PROMPT = ChatPromptTemplate.from_messages(
    [
        SystemMessagePromptTemplate.from_template(DOCS_SYSTEM_PROMPT),
        HumanMessagePromptTemplate.from_template(DOCS_INDEX_HUMAN_PROMPT),
    ]
)